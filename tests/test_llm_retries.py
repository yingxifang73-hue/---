import http.client
import unittest

from short_story_agent.lib.llm import LLMClient, LLMUsage


class LLMRetryTests(unittest.TestCase):
    def test_retries_incomplete_read_from_api_response(self):
        client = LLMClient.__new__(LLMClient)
        client.model = "test-model"
        client.max_retries = 1
        attempts = []

        def flaky_post(payload):
            attempts.append(payload)
            if len(attempts) == 1:
                raise http.client.IncompleteRead(b"")
            return "{}", LLMUsage(input_tokens=1, output_tokens=1, total_tokens=2)

        client._post = flaky_post

        text, usage = client.call("system", "user", max_tokens=100, temperature=0.4)

        self.assertEqual(text, "{}")
        self.assertEqual(usage.total_tokens, 2)
        self.assertEqual(len(attempts), 2)


if __name__ == "__main__":
    unittest.main()
