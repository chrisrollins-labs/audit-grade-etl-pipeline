"""The classifier version stamped on every categorized row.

Bumping this when the rules change makes categorization output attributable: a
row records which version of the rules produced its category, so a later rules
change is a diffable, explainable event rather than a silent reshuffle.
"""

CLASSIFIER_VERSION = "categorize@1.2.0"
