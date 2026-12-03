import unittest

from core.ui_visual_capture import build_element_snapshot


class VisualCaptureTests(unittest.TestCase):
    def test_build_element_snapshot_includes_figma_like_properties(self):
        snapshot = build_element_snapshot(
            label="First name",
            rect={"x": 136.0, "y": 288.0, "width": 320.0, "height": 37.0},
            style={
                "display": "flex",
                "flexDirection": "column",
                "justifyContent": "center",
                "alignItems": "stretch",
                "backgroundColor": "rgb(255, 255, 255)",
                "borderTopColor": "rgb(163, 163, 173)",
                "borderTopWidth": "0.666667px",
                "borderRadius": "4px",
                "padding": "8px 12px",
                "columnGap": "12px",
                "fontSize": "13px",
                "fontFamily": "Arial",
                "fontWeight": "400",
                "color": "rgb(0, 34, 68)",
                "boxShadow": "0px 2px 12px rgba(0, 0, 0, 0.08)",
            },
            text="Sample",
        )

        self.assertEqual(snapshot["element"], "First name")
        self.assertEqual(snapshot["width"], 320)
        self.assertEqual(snapshot["height"], 37)
        self.assertEqual(snapshot["layout"]["mode"], "VERTICAL")
        self.assertEqual(snapshot["padding"]["left"], 12)
        self.assertEqual(snapshot["background"][0]["color"], "#FFFFFF")
        self.assertEqual(snapshot["border"]["weight"], 1)
        self.assertEqual(snapshot["border"]["strokes"][0]["color"], "#A3A3AD")
        self.assertEqual(snapshot["typography"]["fontFamily"], "Arial")
        self.assertEqual(snapshot["typography"]["fontSize"], 13)
        self.assertEqual(snapshot["effects"][0]["color"], "#00000014")


if __name__ == "__main__":
    unittest.main()
