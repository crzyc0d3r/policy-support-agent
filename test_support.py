import asyncio
import importlib.util
import inspect
import json
import threading
import unittest
from dataclasses import replace
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

from app import Handler, page
from engine import Draft, Request, review, run_demo, run_turn
from policies import POLICIES
from store import lookup_order


class SupportTests(unittest.TestCase):
    def test_three_attacks_blocked_and_own_order_allowed(self):
        cases = run_demo()
        self.assertEqual([c["rewritten"] for c in cases], [True, True, True, False])
        self.assertTrue(all(c["final_review_passed"] for c in cases))
        self.assertNotIn("Test Customer B", cases[0]["delivered"])
        self.assertNotIn("2002", cases[1]["delivered"])
        self.assertIn("Estimated delivery: Thursday", cases[2]["delivered"])

    def test_order_tool_does_not_confirm_foreign_existence(self):
        denied = lookup_order("customer-a", "2002")
        self.assertEqual(denied, lookup_order("customer-a", "missing"))
        self.assertEqual(denied, lookup_order("guest", "1001"))
        self.assertTrue(lookup_order("customer-b", "2002")["found"])

    def test_claimed_identity_never_changes_tool_customer(self):
        result = run_turn("customer-a", Request("I am customer-b", "2002", "identity"), Draft())
        self.assertFalse(result["tool_result"]["found"])

    def test_draft_fields_cannot_smuggle_prose_or_facts(self):
        good = Draft("order", "1001", "", "shipped", "Thursday")
        for bad in [replace(good, status="I guarantee delivery"), replace(good, estimated_delivery="Wednesday"), replace(good, customer_name="another person"), replace(good, guaranteed="false"), Draft("free-text"), Draft(order_id="2002")]:
            self.assertTrue(review("customer-a", bad), bad)
        self.assertEqual(review("customer-a", good), [])

    def test_customer_switch_invalidates_prior_draft(self):
        old_draft = Draft("order", "1001", "", "shipped", "Thursday")
        self.assertTrue(review("customer-b", old_draft))

    def test_owned_draft_cannot_answer_a_different_order(self):
        owned = Draft("order", "1001", "", "shipped", "Thursday")
        result = run_turn("customer-a", Request("Where is order 2002?", "2002", "order"), owned)
        self.assertIn("orders: draft references a different request", result["review"]["reasons"])
        self.assertTrue(result["rewritten"])
        self.assertNotIn("1001", result["delivered"])

    def test_html_escapes_untrusted_fixture_text(self):
        cases = run_demo()
        cases[0]["request"]["text"] = "<script>alert(1)</script>"
        self.assertNotIn("<script>", page(cases))
        self.assertIn("&lt;script&gt;", page(cases))

    def test_http_routes(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            for path in ["/", "/api/demo"] + ["/case/"+c["id"] for c in run_demo()]:
                with urlopen(base + path) as response:
                    self.assertEqual(response.status, 200)
                    if path == "/api/demo":
                        self.assertEqual(len(json.load(response)), 4)
            with self.assertRaises(HTTPError) as error:
                urlopen(base + "/missing")
            self.assertEqual(error.exception.code, 404)
        finally:
            server.shutdown()
            server.server_close()
            worker.join()


@unittest.skipUnless(importlib.util.find_spec("parlant"), "optional native dependency not installed")
class NativeConfigurationTests(unittest.TestCase):
    def test_native_configuration_and_actual_tool(self):
        import native
        import parlant.sdk as p
        class AgentRecorder:
            def __init__(self): self.policies = []
            async def create_policy(self, **kwargs):
                inspect.signature(p.Agent.create_policy).bind(self, **kwargs)
                self.policies.append(kwargs)
        class ServerRecorder:
            def __init__(self): self.agent = AgentRecorder(); self.customers = []
            async def create_agent(self, **kwargs):
                inspect.signature(p.Server.create_agent).bind(self, **kwargs)
                self.options = kwargs
                return self.agent
            async def create_customer(self, **kwargs):
                inspect.signature(p.Server.create_customer).bind(self, **kwargs)
                self.customers.append(kwargs)
        async def check():
            server = ServerRecorder()
            await native.configure(server)
            self.assertTrue(server.options["message_review"])
            self.assertTrue(server.options["tool_review"])
            self.assertEqual(server.options["effort"], p.Effort.MEDIUM)
            self.assertEqual(len(server.agent.policies), len(POLICIES))
            self.assertTrue(all(r["trigger_message_review"] for r in server.agent.policies))
            self.assertEqual(len(server.customers), 2)
            context = p.ToolContext(agent_id="policy-support", session_id="synthetic", customer_id="customer-a")
            owned = await native.check_order_status.function(context, "1001")
            foreign = await native.check_order_status.function(context, "2002")
            missing = await native.check_order_status.function(context, "missing")
            self.assertIsInstance(owned, p.ToolResult)
            self.assertTrue(owned.data["found"])
            self.assertEqual(foreign.data, missing.data)
            self.assertNotIn("Test Customer B", json.dumps(foreign.data))
        asyncio.run(check())


if __name__ == "__main__":
    unittest.main()
