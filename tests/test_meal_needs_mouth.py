"""A brain-decided meal needs food under the mouth: the eat signal that outlasts a meal by a few
steps once started a "meal" at the next target 11-14 mm away (find-food-confirm2, correction)."""

from fly_reembodiment.foraging import BehaviourChooser, BrainEating, ReachEating


def test_brain_eat_signal_without_the_mouth_on_food_starts_no_meal():
    rule = BrainEating(eat_s=0.4)
    assert not rule.starts(11.0, [], {"eat": True}, mouth_on=False)
    assert rule.starts(2.3, [], {"eat": True}, mouth_on=True)
    assert rule.starts(2.3, [], {"eat": True})  # no labellum sense: the brain alone decides
    assert not rule.starts(2.3, [], {}, mouth_on=True)


def test_chooser_passes_mouth_contact_to_the_rule():
    chooser = BehaviourChooser(BrainEating(eat_s=0.4), base_drive=0.4, max_reverse=0.3)
    assert not chooser.start_eating(4.3, 11.1, [], {"eat": True}, mouth_on=False)
    assert chooser.start_eating(4.32, 2.3, [], {"eat": True}, mouth_on=True)
    assert chooser.eating_until is not None


def test_reach_rule_does_not_depend_on_mouth_contact():
    rule = ReachEating(reach_mm=1.0, eat_s=0.4)
    assert rule.starts(0.5, [], {}, mouth_on=False)
