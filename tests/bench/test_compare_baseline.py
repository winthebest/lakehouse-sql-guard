"""The comparison of the checker's verdicts with a recorded baseline."""

from bench.leakage import compare_baseline as cmp

LEAKY = ["leaky", 1.0, ["L1"]]
CLEAN = ["clean", 0.0, []]


def reading(static, combined=None):
    return {"static": static, "combined": combined or static}


def test_a_lost_leaky_case_a_new_flag_and_a_fixed_clean_case_are_told_apart():
    was = {
        "x_leaky_a": reading(LEAKY),
        "x_leaky_b": reading(LEAKY),
        "x_clean_a": reading(CLEAN),
        "x_clean_b": reading(LEAKY),
    }
    now = {
        "x_leaky_a": reading(CLEAN, LEAKY),  # static lost, combined kept
        "x_leaky_b": reading(LEAKY),
        "x_clean_a": reading(LEAKY),
        "x_clean_b": reading(CLEAN),
    }
    got = cmp.compare_split(was, now)
    assert got["leaky_lost"] == {"static": ["x_leaky_a"], "combined": []}
    assert got["clean_newly_flagged"] == {"static": ["x_clean_a"], "combined": ["x_clean_a"]}
    assert got["clean_fixed"] == {"static": ["x_clean_b"], "combined": ["x_clean_b"]}
    assert got["verdict_changed"] == 3
    assert got["rule_ids_changed"] == ["x_clean_a", "x_clean_b", "x_leaky_a"]


def test_rule_ids_alone_can_change_without_a_verdict_change():
    was = {"x_leaky": reading(["leaky", 1.0, ["L1"]])}
    now = {"x_leaky": reading(["leaky", 1.0, ["L2"]])}
    got = cmp.compare_split(was, now)
    assert got["verdict_changed"] == 0 and got["rule_ids_changed"] == ["x_leaky"]


def test_an_earlier_compare_file_turns_into_the_verdicts_it_implies():
    baseline = {"leakage": {"s": {"c_clean_1": reading(LEAKY), "c_clean_2": reading(LEAKY)}}}
    earlier = {"rule_changes": {"s": {"c_clean_1": {"was": reading(LEAKY), "now": reading(CLEAN)}}}}
    implied = cmp.implied_by(baseline, earlier)
    assert implied["s"]["c_clean_1"] == reading(CLEAN) and implied["s"]["c_clean_2"] == reading(
        LEAKY
    )
    assert baseline["leakage"]["s"]["c_clean_1"] == reading(LEAKY)  # not changed in place


def test_a_dbt_model_that_stopped_being_leaky_is_listed():
    was = {"round2": {"a/b": {"models": {"m": {"verdict": "leaky"}, "n": {"verdict": "clean"}}}}}
    now = {
        "round2": {"a/b": {"models": {"m": {"verdict": "unverifiable"}, "n": {"verdict": "clean"}}}}
    }
    assert cmp.realworld_lost(was, now) == ["round2/a/b/m"]
    assert cmp.realworld_lost(was, was) == []
