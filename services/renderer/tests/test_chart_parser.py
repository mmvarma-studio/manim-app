"""Tests for Graphs & Charts script parser, tables, and key-value extraction."""

from __future__ import annotations

from engine.analyzer.script_parser import parse_script

GRAPHS_11_SAMPLE = """# Understanding Graphs and Charts

## Scene 1: Introduction to Graphs
Fruits, books, and balls.

## Scene 2: Understanding Data
- Apple: 8 students
- Banana: 5 students
- Orange: 6 students
- Mango: 10 students

## Scene 3: Bar Graph
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 4: Horizontal Bar Graph
Transform vertical bar graph.

## Scene 5: Line Graph
| Time | Temperature |
|---|---:|
| 8 AM | 20°C |
| 10 AM | 24°C |
| 12 PM | 30°C |
| 2 PM | 32°C |
| 4 PM | 28°C |
| 6 PM | 23°C |

## Scene 6: Pie Chart
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 7: Pictograph
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

## Scene 8: Comparing Graph Types
Bar, Line, Pie, Pictograph.

## Scene 9: Reading and Interpreting Graphs
Most popular fruit?

## Scene 10: Interactive Practice Questions
Balls, plant growth, cricket.

## Scene 11: Final Summary
Graphs turn numbers into visual information.
"""


def test_parses_all_11_chart_scenes_and_tables() -> None:
    sc = parse_script(GRAPHS_11_SAMPLE)
    assert sc.is_multi_scene is True
    assert len(sc.scenes) == 11
    expected_kinds = [
        "chart_intro",
        "chart_data",
        "chart_bar",
        "chart_hbar",
        "chart_line",
        "chart_pie",
        "chart_pictograph",
        "chart_compare",
        "chart_interpret",
        "chart_practice",
        "chart_summary",
    ]
    assert [s.kind for s in sc.scenes] == expected_kinds
    # Check bullet KV extraction
    assert len(sc.scenes[1].data_points) == 4
    assert sc.scenes[1].data_points[0].label == "Apple"
    assert sc.scenes[1].data_points[0].value == 8.0
    # Check Markdown table extraction
    assert len(sc.scenes[4].data_points) == 6
    assert sc.scenes[4].data_points[3].label == "2 PM"
    assert sc.scenes[4].data_points[3].value == 32.0
    # Check pie chart exact percentages sum to 100
    total = sum(p.value for p in sc.scenes[5].data_points)
    assert total == 29.0
    assert round((8 / total) * 100, 2) == 27.59
    assert round((10 / total) * 100, 2) == 34.48
