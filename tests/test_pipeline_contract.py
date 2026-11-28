import unittest

from worker.pipeline_contract import GateError, ProductionState, validate_job_payload


class PipelineContractTests(unittest.TestCase):
    def test_default_state_has_all_approval_gates_closed(self):
        state = ProductionState("VFD fundamentals")
        self.assertEqual(state.language, "Both")
        self.assertFalse(any(state.approvals.values()))
        self.assertFalse(state.publication_enabled)
        self.assertFalse(state.can_publish())

    def test_script_must_be_approved_before_storyboard(self):
        state = ProductionState("VFD fundamentals")
        with self.assertRaisesRegex(GateError, "Script approval"):
            state.advance("research")
        state.advance("research")
        state.advance("script_review")
        with self.assertRaisesRegex(GateError, "Script approval"):
            state.advance("storyboard_review")
        state.approve("script", True)
        state.advance("storyboard_review")

    def test_storyboard_and_assets_require_approval(self):
        state = ProductionState("Motor control")
        state.stage = "storyboard_review"
        with self.assertRaisesRegex(GateError, "Storyboard approval"):
            state.advance("asset_review")
        state.approve("storyboard", True)
        state.advance("asset_review")
        with self.assertRaisesRegex(GateError, "Asset approval"):
            state.advance("audio")

    def test_final_approval_only_marks_ready_not_publishable(self):
        state = ProductionState("PLC diagnostics")
        state.stage = "final_review"
        with self.assertRaisesRegex(GateError, "Final user approval"):
            state.advance("ready_for_manual_publish")
        state.approve("final", True)
        state.advance("ready_for_manual_publish")
        self.assertFalse(state.can_publish())
        self.assertFalse(state.publication_enabled)

    def test_invalid_language_and_empty_topic_are_rejected(self):
        with self.assertRaises(GateError):
            validate_job_payload({"topic": "   ", "language": "Both"})
        with self.assertRaises(GateError):
            validate_job_payload({"topic": "VFD", "language": "Klingon"})

    def test_payload_defaults_to_bilingual_mode(self):
        result = validate_job_payload({"topic": "VFD commissioning"})
        self.assertEqual(result["language"], "Both")
        self.assertEqual(result["stage"], "intake")
        self.assertFalse(result["publication_enabled"])


if __name__ == "__main__":
    unittest.main()
