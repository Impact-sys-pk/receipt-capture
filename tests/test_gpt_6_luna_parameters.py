r"""Both OpenAI calls move to gpt-6-luna with no thinking. 2026-12-19.

Brief `PROMPT_claude_code_2026-12-19_gpt_6_luna_no_thinking.md`, amendments
659, 660 and 661 of `2026-07-25_CONSOLE_DESIGN.md`. OpenAI retires `gpt-4o`
from its API on 14 January 2027.

**What each call sends is asserted here, parameter by parameter.** The model,
`reasoning_effort`, the cap parameter and its value, and for the receipt reader
that the sentence of amendment 660 is in the prompt it sends.

**The fake clients are held to the installed SDK's own signature**, so a
keyword the real `openai` would refuse is refused here too. That is the lesson
of `tests/test_attachments_stage_one.py`'s `TheStubIsHeldToTheRealSignatureTest`:
`temperature=0` sat on the Haiku call for eleven weeks while a stub taking any
keyword kept the suite green and every real call raised `TypeError`.

No live call to OpenAI is made anywhere in this file.
"""

import ast
import functools
import inspect
import json
import os
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

import config
import source_guards
from worker.categorisation import engine as engine_module
from worker.extraction import openai_vision
from worker.extraction.openai_vision import (
    EXTRACTION_MAX_COMPLETION_TOKENS, EXTRACTION_REASONING_EFFORT,
    MULTIPLE_RECEIPTS_INSTRUCTION, OpenAIVisionExtractor, _SYSTEM_PROMPT)

#: Amendment 660's wording, copied here from the brief rather than imported,
#: so a rewording of the constant in production goes red instead of being
#: compared with itself.
SENTENCE = (
    "An image may show more than one separate receipt. If it does, return a "
    "JSON array holding one object per receipt, in the format above, in the "
    "order the receipts appear, and include every receipt you can see. If the "
    "image shows one receipt, return one JSON object on its own, with no array "
    "around it.")

ONE_RECEIPT = '{"supplier_name": "Shell", "gross_amount": 10.00}'


@functools.lru_cache(maxsize=None)
def _real_parameters(method):
    """The keyword names the INSTALLED `openai` takes on one method.

    **Read in a child process**, because about forty test files put a fake
    `openai` module into `sys.modules` before importing the pipeline, and in a
    full run one of them gets there first. The child imports the real package.
    """
    code = (
        "import inspect, json; from openai import OpenAI; "
        "c = OpenAI(api_key='x'); "
        f"print(json.dumps(list(inspect.signature({method}).parameters)))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True,
                         text=True, check=True, cwd=source_guards.REPO_ROOT)
    return frozenset(json.loads(out.stdout))


def _held_to_the_sdk(method, record, reply):
    """A stand-in for one SDK method that refuses what the real one refuses."""
    real = _real_parameters(method)

    def call(**kwargs):
        strangers = set(kwargs) - real
        if strangers:
            raise TypeError(f"the installed openai does not take {sorted(strangers)}")
        record.append(kwargs)
        return reply

    return call


class TheReceiptReaderTest(unittest.TestCase):
    """`OpenAIVisionExtractor.extract()` through a fake client."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".jpg")
        os.write(fd, b"not really a jpeg")
        os.close(fd)
        self.addCleanup(os.remove, self.path)
        self.sent = []
        reply = SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=ONE_RECEIPT))])
        self.extractor = OpenAIVisionExtractor()
        self.extractor._client = SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=_held_to_the_sdk("c.chat.completions.create", self.sent, reply))))
        self.extractor.extract(self.path, "x.jpg")
        self.kwargs, = self.sent

    def test_the_model_is_the_configured_one(self):
        self.assertEqual(self.kwargs["model"], config.OPENAI_MODEL)

    def test_no_thinking(self):
        self.assertEqual(EXTRACTION_REASONING_EFFORT, "none")
        self.assertEqual(self.kwargs["reasoning_effort"], "none")

    def test_the_cap_is_max_completion_tokens_at_25000(self):
        self.assertEqual(EXTRACTION_MAX_COMPLETION_TOKENS, 25000)
        self.assertEqual(self.kwargs["max_completion_tokens"], 25000)

    def test_max_tokens_is_not_sent(self):
        """gpt-6-luna rejects it, amendment 659."""
        self.assertNotIn("max_tokens", self.kwargs)

    def test_the_call_sends_nothing_else(self):
        self.assertEqual(
            set(self.kwargs),
            {"model", "messages", "reasoning_effort", "max_completion_tokens"})

    def test_the_sentence_reaches_the_model(self):
        system = self.kwargs["messages"][0]
        self.assertEqual(system["role"], "system")
        self.assertIn(SENTENCE, system["content"])

    def test_the_sentence_is_on_its_own_line_at_the_end_of_the_prompt(self):
        self.assertEqual(MULTIPLE_RECEIPTS_INSTRUCTION, SENTENCE)
        self.assertTrue(_SYSTEM_PROMPT.endswith("\n" + SENTENCE))

    def test_the_rest_of_the_prompt_is_unchanged(self):
        """Nothing before the sentence moved, supplier name included,
        amendment 661 decision 2."""
        before = _SYSTEM_PROMPT[: -len("\n" + SENTENCE)]
        self.assertTrue(before.startswith("You are a receipt data extractor."))
        self.assertTrue(before.endswith(
            "List at most 40 lines; if there are more, list the first 40."))
        self.assertIn('"supplier_name": "string or null"', before)


class TheClassifierTest(unittest.TestCase):
    """Layer 5, `_ai_suggest()`'s call, read off the syntax tree."""

    def _keywords(self):
        tree = source_guards.tree_of("worker", "categorisation", "engine.py")
        found = [
            {k.arg: ast.unparse(k.value) for k in node.keywords}
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and ast.unparse(node.func).endswith("completions.parse")]
        self.assertEqual(len(found), 1, "the classifier call has moved, gone or doubled")
        return found[0]

    def test_no_thinking_whatever_the_extractor_does(self):
        """Its own constant, not the extractor's, so a change to the reader's
        setting cannot reach it. Amendment 340, and 659 on why."""
        self.assertEqual(engine_module.CLASSIFIER_REASONING_EFFORT, "none")
        self.assertEqual(self._keywords()["reasoning_effort"],
                         "CLASSIFIER_REASONING_EFFORT")

    def test_the_model_is_the_configured_one(self):
        self.assertEqual(self._keywords()["model"], "config.OPENAI_MODEL")

    def test_the_repeatable_settings_stay(self):
        kw = self._keywords()
        self.assertEqual(kw["temperature"], "CLASSIFIER_TEMPERATURE")
        self.assertEqual(kw["seed"], "CLASSIFIER_SEED")

    def test_the_parameters_are_ones_the_sdk_takes(self):
        real = _real_parameters("c.beta.chat.completions.parse")
        for name in self._keywords():
            with self.subTest(name=name):
                self.assertIn(name, real)


class TheModelSettingTest(unittest.TestCase):
    """One setting for both calls, defaulting to gpt-6-luna."""

    def test_the_default_in_config_is_gpt_6_luna(self):
        """Read from the file and not from the imported module, because `.env`
        sets `OPENAI_MODEL` and would otherwise decide what this test sees."""
        tree = source_guards.tree_of("config.py")
        defaults = [
            node.value.args[1].value for node in ast.walk(tree)
            if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "OPENAI_MODEL" for t in node.targets)]
        self.assertEqual(defaults, ["gpt-6-luna"])

    def test_the_example_env_names_gpt_6_luna(self):
        text = (source_guards.REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("OPENAI_MODEL=gpt-6-luna", text.splitlines())
        self.assertNotIn("gpt-4o", text)

    def test_both_calls_read_the_one_setting(self):
        self.assertIn("self._model = config.OPENAI_MODEL",
                      inspect.getsource(openai_vision.OpenAIVisionExtractor.__init__))


if __name__ == "__main__":
    unittest.main()
