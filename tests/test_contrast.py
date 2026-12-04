"""The contrast formula is the WCAG 2.x definition, locked to published pairs."""

from generator.contrast import color_for_ratio, contrast_ratio, relative_luminance


def test_black_and_white_are_21_to_1():
    assert relative_luminance((0, 0, 0)) == 0
    assert relative_luminance((255, 255, 255)) == 1
    assert contrast_ratio((0, 0, 0), (255, 255, 255)) == 21
    assert contrast_ratio((255, 255, 255), (0, 0, 0)) == 21


def test_identical_colors_are_1_to_1():
    assert contrast_ratio((20, 40, 60), (20, 40, 60)) == 1


def test_wcag_gray_boundary():
    # #767676 on white is the published pair just above 4.5:1.
    # #777777 on white falls below it.
    passing = contrast_ratio((0x76, 0x76, 0x76), (255, 255, 255))
    failing = contrast_ratio((0x77, 0x77, 0x77), (255, 255, 255))
    assert 4.5 < passing < 4.6
    assert failing < 4.5


def test_difficulty_colors_stay_on_their_side_of_4_5():
    text = (20, 24, 32)
    background = (250, 248, 244)
    easy, easy_ratio = color_for_ratio(text, background, 2.6, 2.2, 3.2)
    hard, hard_ratio = color_for_ratio(text, background, 4.2, 4.05, 4.42)
    decoy, decoy_ratio = color_for_ratio(text, background, 4.8, 4.65, 5.0)
    assert easy != hard
    assert 2.2 <= easy_ratio <= 3.2
    assert 4.05 <= hard_ratio <= 4.42
    assert hard_ratio < 4.5
    assert decoy_ratio >= 4.5


def test_ratio_is_symmetric():
    left = (12, 80, 200)
    right = (240, 230, 210)
    assert contrast_ratio(left, right) == contrast_ratio(right, left)
