from docsum import quality

ORIGINAL = ("Order 10265 was placed on 2016-07-25 by Blondel in Strasbourg. "
            "Total Price: 1176.0 for Alice Mutton and Outback Lager. " * 3)


def test_grounded_summary_scores_full_marks_on_numbers():
    summary = "## Summary\nOrder 10265 from Blondel. Total 1176.0 on 2016-07-25.\n\n## Key points\n- Strasbourg"
    assert quality.check_numbers_in_source(ORIGINAL, summary).score == 10


def test_invented_number_is_detected():
    summary = "## Summary\nOrder 10265 had a total of 5000.0. Done.\n\n## Key points\n- x"
    result = quality.check_numbers_in_source(ORIGINAL, summary)
    assert result.score < 10 and "5000.0" in " ".join(result.notes)


def test_decimal_comma_and_trailing_zero_match():
    assert quality._normalize("1176,0") == quality._normalize("1176.0") == "1176"


def test_repetition_detected():
    summary = "## Summary\n" + "contract " * 5
    assert quality.check_repetition(summary).score < 10


def test_missing_dates_and_names_reduce_key_info_score():
    assert quality.check_key_info(ORIGINAL, "## Summary\nshort.").score < 10


def test_report_total():
    results = quality.run_all(ORIGINAL, "## Summary\nOrder 10265 on 2016-07-25. Total 1176.0 for Blondel.\n\n## Key points\n- Strasbourg")
    text = quality.report_markdown(results)
    assert "/40" in text and "not truth" in text
