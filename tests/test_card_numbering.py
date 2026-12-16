import importlib.util
import unittest
from pathlib import Path


def _load_card_numbering_module():
    module_name = "card_numbering_under_test"
    module_path = Path(__file__).resolve().parents[1] / "bin" / "card_numbering.py"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class CardNumberingTests(unittest.TestCase):
    def setUp(self):
        self.module = _load_card_numbering_module()

    def _generate_plan(self, cards):
        return self.module.generate_numbering_plan(
            cards_data=cards,
            encounter_sets=[],
            no_encounter_position="before",
            start_number=1,
        )

    def test_class_order_puts_multiclass_after_neutral(self):
        cards = [
            {"filename": "guardian-2.card", "name": "守护二级", "type": "事件卡", "class": "守护者", "level": 2},
            {"filename": "seeker-0.card", "name": "探求零级", "type": "技能卡", "class": "探求者", "level": 0},
            {"filename": "guardian-0.card", "name": "守护零级", "type": "支援卡", "class": "守护者", "level": 0},
            {"filename": "mystic-1.card", "name": "潜修一级", "type": "事件卡", "class": "潜修者", "level": 1},
            {"filename": "rogue-0.card", "name": "流浪零级", "type": "事件卡", "class": "流浪者", "level": 0},
            {"filename": "survivor-3.card", "name": "生存三级", "type": "支援卡", "class": "生存者", "level": 3},
            {"filename": "multiclass-0.card", "name": "多职零级", "type": "事件卡", "class": "多职阶", "level": 0},
            {"filename": "neutral-0.card", "name": "中立零级", "type": "支援卡", "class": "中立", "level": 0},
        ]

        plan = self._generate_plan(cards)

        self.assertEqual(
            [item["filename"] for item in plan],
            [
                "guardian-0.card",
                "guardian-2.card",
                "seeker-0.card",
                "mystic-1.card",
                "rogue-0.card",
                "survivor-3.card",
                "neutral-0.card",
                "multiclass-0.card",
            ],
        )

    def test_priority_and_creation_order(self):
        cards = [
            dict(filename="skill", type="技能卡", level=0, file_created=2),
            dict(filename="event", type="事件卡", level=2, file_created=4),
            dict(filename="asset", type="支援卡", level=4, file_created=1),
            dict(filename="seeker", type="调查员", file_created=3),
        ]
        for card in cards:
            card["class"] = "探求者" if card["filename"] == "seeker" else "守卫者"

        def names(**options):
            return [c["filename"] for c in self.module.generate_numbering_plan(cards, [], sort_options=options)]
        self.assertEqual(names(), ["seeker", "asset", "event", "skill"])
        self.assertEqual(names(keys=["type", "class"]), ["seeker", "asset", "event", "skill"])
        self.assertEqual(names(keys=["class", "level"]), ["seeker", "skill", "event", "asset"])
        self.assertEqual(names(keys=["created"]), ["seeker", "asset", "skill", "event"])
        self.assertEqual(names(keys=["created"], newest_first=True), ["seeker", "event", "skill", "asset"])

    def test_unknown_dates_last_and_ties_keep_draft_order(self):
        cards = [dict(filename="missing"), dict(filename="b", file_created=4), dict(filename="a", file_created=4)]
        plan = self.module.generate_numbering_plan(cards, [], start_number=17,
                                                  sort_options={"keys": ["created"], "newest_first": True})
        self.assertEqual([r["filename"] for r in plan], ["b", "a", "missing"])
        self.assertEqual([r["card_number"] for r in plan], ["17", "18", "19"])

    def test_signature_variants_and_shared_signatures(self):
        config = {"signatures": [{"path": "sig"}]}
        cards = [
            dict(filename="parallel", type="调查员", duplicate_of="main", tts_config=config, file_created=1),
            dict(filename="sig", type="敌人卡", file_created=2),
            dict(filename="alt", signature_base="sig", type="技能卡", file_created=3),
            dict(filename="main", type="调查员", tts_config=config, file_created=4),
        ]
        for linked, expected in [(True, ["parallel","main","sig","alt"]), (False, ["parallel","main","sig","alt"])]:
            result = self.module.sort_cards_in_group(cards, {"keys":["created"], "keep_related":linked})
            self.assertEqual([r["filename"] for r in result], expected)

    def test_all_investigators_and_signatures_before_class_type_level(self):
        cards = [
            dict(filename="event", type="事件卡", level=0),
            dict(filename="asset3", type="支援卡", level=3),
            dict(filename="asset0", type="大画-支援卡", level=0),
            dict(filename="enemy", type="敌人卡", encounter_group="E", quantity=1),
            dict(filename="weakness", type="敌人卡", encounter_group="E", quantity=2),
            dict(filename="inv2", type="调查员", tts_config={"signatures":[{"path":"weakness"}]}),
            dict(filename="inv1", type="调查员", tts_config={"signatures":[{"path":"sig"}]}),
            dict(filename="sig", type="技能卡"),
        ]
        for card in cards:
            card["class"] = "探求者" if card["filename"] == "inv2" else "守卫者"
        plan = self.module.generate_numbering_plan(cards, [{"name":"E"}], start_number=8)
        self.assertEqual([r["filename"] for r in plan],
                         ["inv1", "sig", "inv2", "weakness", "asset0", "asset3", "event", "enemy"])
        self.assertEqual(plan[3]["encounter_group_number"], "1-2/3")
        self.assertEqual(plan[-1]["encounter_group_number"], "3/3")
        self.assertEqual(plan[-1]["card_number"], "15")

    def test_group_order_and_ranges_after_sorting(self):
        cards = [dict(filename="a", encounter_group="set", quantity=2, file_created=3),
                 dict(filename="b", encounter_group="set", quantity=1, file_created=2),
                 dict(filename="c", file_created=1)]
        plan = self.module.generate_numbering_plan(cards, [{"name":"set"}], "after", 8,
                                                  sort_options={"keys":["created"]})
        self.assertEqual([(c["filename"], c["encounter_group_number"]) for c in plan],
                         [("b", "1/3"), ("a", "2-3/3"), ("c", "")])

    def test_no_silent_card_loss(self):
        cards = [dict(filename="a", bonded_to="b"), dict(filename="b", bonded_to="a")]
        with self.assertRaises(ValueError):
            self.module.sort_cards_in_group(cards)
        for keys in [[], ["type","type"], ["other"]]:
            with self.assertRaises(ValueError):
                self.module.parse_sort({"keys":keys})

    def test_creation_time_fallback(self):
        parse = self.module.stored_creation_time
        self.assertEqual(parse("2024-01-01T00:00:00Z"), parse(1704067200000))
        self.assertEqual(parse("1704067200"), 1704067200)
        self.assertIsNone(parse(""))

    def test_investigator_is_followed_by_signature_cards(self):
        cards = [
            {
                "filename": "zoey.card",
                "name": "柔伊",
                "type": "调查员",
                "class": "守护者",
                "tts_config": {
                    "version": "v2",
                    "signatures": [
                        {"path": "sig-weapon.card", "count": 1},
                        {"path": "sig-weakness.card", "count": 1},
                        {"path": "sig-location.card", "count": 1},
                    ],
                },
            },
            {"filename": "sig-weapon.card", "name": "十字架", "type": "支援卡", "class": "守护者", "level": 0},
            {"filename": "sig-location.card", "name": "隐秘小巷", "type": "地点卡", "class": "弱点", "level": -1},
            {"filename": "sig-weakness.card", "name": "猎物", "type": "诡计卡", "class": "弱点", "level": -1},
            {"filename": "guardian-other.card", "name": "守护泛用卡", "type": "事件卡", "class": "守护者", "level": 0},
        ]

        plan = self._generate_plan(cards)

        self.assertEqual(
            [item["filename"] for item in plan[:5]],
            [
                "zoey.card",
                "sig-weapon.card",
                "sig-location.card",
                "sig-weakness.card",
                "guardian-other.card",
            ],
        )

    def test_large_art_signature_cards_use_their_base_type_priority(self):
        cards = [
            {
                "filename": "platinum/ins.card",
                "name": "白金",
                "type": "调查员",
                "class": "守护者",
                "tts_config": {
                    "version": "v2",
                    "signatures": [
                        {"path": "platinum/weak.card", "count": 1},
                        {"path": "platinum/asset.card", "count": 1},
                    ],
                },
            },
            {
                "filename": "platinum/weak.card",
                "name": "厌烦",
                "type": "诡计卡",
                "class": "弱点",
                "level": -1,
            },
            {
                "filename": "platinum/asset.card",
                "name": "天马视域",
                "type": "大画-支援卡",
                "class": "守护者",
                "level": 0,
            },
        ]

        plan = self._generate_plan(cards)

        self.assertEqual(
            [item["filename"] for item in plan],
            [
                "platinum/ins.card",
                "platinum/asset.card",
                "platinum/weak.card",
            ],
        )

    def test_bonded_cards_follow_parent_card(self):
        cards = [
            {
                "filename": "tome.card",
                "name": "古卷",
                "type": "支援卡",
                "class": "探求者",
                "level": 2,
                "id": "tome-base",
            },
            {
                "filename": "secret.card",
                "name": "秘语",
                "type": "事件卡",
                "class": "探求者",
                "level": 0,
                "bonded_to": "tome-base",
            },
            {
                "filename": "other.card",
                "name": "别的探求者卡",
                "type": "支援卡",
                "class": "探求者",
                "level": 3,
            },
        ]

        plan = self._generate_plan(cards)

        self.assertEqual(
            [item["filename"] for item in plan],
            ["tome.card", "secret.card", "other.card"],
        )

    def test_investigator_mini_cards_are_ignored_during_numbering(self):
        cards = [
            {"filename": "mini.card", "name": "柔伊小卡", "type": "调查员小卡", "class": "守护者"},
            {"filename": "guardian.card", "name": "守护卡", "type": "事件卡", "class": "守护者", "level": 0},
        ]

        plan = self._generate_plan(cards)

        self.assertEqual([item["filename"] for item in plan], ["guardian.card"])


if __name__ == "__main__":
    unittest.main()
