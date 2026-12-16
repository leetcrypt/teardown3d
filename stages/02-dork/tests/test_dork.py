import json, sys, unittest
from pathlib import Path

STAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(STAGE.parents[1] / "shared" / "lib"))
import dork  # noqa: E402
import contracts as C  # noqa: E402

def fx(name):
    return json.loads((STAGE / "fixtures" / name).read_text())


class BuildQueries(unittest.TestCase):
    def setUp(self):
        self.doc = dork.build_queries(fx("identity_drill.json"))
        self.qs = self.doc["queries"]
        self.text = [q["query"] for q in self.qs]

    def test_output_satisfies_contract(self):
        self.assertEqual(C.validate_queries(self.doc), [])

    def test_every_intent_allowed_for_a_corded_tool_covered(self):
        # a cordless drill is electrical but has no radio: everything except FCC
        self.assertEqual({q["intent"] for q in self.qs}, set(C.INTENTS) - {"fcc"})

    def test_model_quoted_exactly(self):
        self.assertTrue(any('"GSR 12V-15"' in t for t in self.text))

    def test_model_candidates_or_joined(self):
        self.assertTrue(any('"GSR 12V-15" OR "GSR12V-15"' in t for t in self.text))

    def test_manual_queries_use_filetype_pdf(self):
        manuals = [q["query"] for q in self.qs if q["intent"] == "service_manual"]
        self.assertTrue(manuals and all("filetype:pdf" in t for t in manuals))

    def test_cad_queries_ask_for_cad_formats(self):
        cad = " ".join(q["query"] for q in self.qs if q["intent"] == "cad")
        for ext in ("step", "stp", "igs"):
            self.assertIn(ext, cad)

    def test_fcc_and_patent_use_site_operator(self):
        radio = dork.build_queries(fx("identity_speaker.json"))["queries"]
        for qs, intent, site in ((radio, "fcc", "fccid.io"), (self.qs, "patent", "patents.google.com")):
            self.assertTrue(any(f"site:{site}" in q["query"] for q in qs if q["intent"] == intent))

    def test_no_duplicates(self):
        self.assertEqual(len(self.text), len(set(self.text)))

    def test_ids_sequential_and_sorted_by_priority(self):
        self.assertEqual([q["id"] for q in self.qs], [f"Q{i:03d}" for i in range(1, len(self.qs) + 1)])
        prios = [q["priority"] for q in self.qs]
        self.assertEqual(prios, sorted(prios))

    def test_deterministic(self):
        self.assertEqual(self.doc, dork.build_queries(fx("identity_drill.json")))


def queries(name, **over):
    return dork.build_queries({**fx(name), **over})["queries"]


class Distinctive(unittest.TestCase):
    def test_size_classes_and_words_are_not_distinctive(self):
        for v in ("No. 10", "#10", "nr 10", "Flip 5", "Original Kettle", "One-Touch Silver", "Original Kettle 57cm", "22 in", ""):
            self.assertFalse(dork.is_distinctive(v), v)

    def test_part_codes_are_distinctive(self):
        for v in ("RD-M360", "GSR 12V-15", "DCD771", "550P", "741001", "KSM150PS", "17HS4401"):
            self.assertTrue(dork.is_distinctive(v), v)


class BrandAndCategory(unittest.TestCase):
    """Blind-trial finding: '("No. 10" OR "#10") parts list' with no brand/category returned junk."""

    def test_generic_model_queries_all_carry_brand_and_category(self):
        for q in queries("identity_grinder.json"):
            t = q["query"].lower()
            self.assertIn("husqvarna", t, q)
            self.assertTrue("meat grinder" in t or "köttkvarn" in t, q)

    def test_distinctive_model_queries_carry_the_model_or_brand_and_category(self):
        for q in queries("identity_derailleur.json"):
            t = q["query"]
            self.assertTrue("RD-M3" in t or ("Shimano" in t and "derailleur" in t), q)

    def test_kettle_uses_the_catalogue_number_alone_and_the_name_with_brand(self):
        text = [q["query"] for q in queries("identity_kettle.json")]
        self.assertTrue(any('"741001"' in t for t in text))
        named = [t for t in text if '"Original Kettle"' in t]
        self.assertTrue(named and all('"Weber"' in t and "charcoal kettle grill" in t for t in named))


class AllCandidates(unittest.TestCase):
    def test_every_candidate_is_used(self):
        text = " ".join(q["query"] for q in queries("identity_derailleur.json"))
        for name in ("RD-M360", "RD-M390", "RD-M3000", "RDM360"):
            self.assertIn(f'"{name}"', text)

    def test_superstring_candidates_are_covered_by_the_shorter_phrase(self):
        text = " ".join(q["query"] for q in queries("identity_derailleur.json"))
        self.assertNotIn('"RD-M360-SGS"', text)   # "RD-M360" already matches it

    def test_total_is_capped(self):
        many = [f"XK-{i}00" for i in range(1, 30)]
        qs = queries("identity_derailleur.json", model_candidates=many)
        self.assertLessEqual(len(qs), dork.MAX_QUERIES)
        self.assertEqual(C.validate_queries({"schema": "teardown3d.queries/1", "queries": qs}), [])

    def test_primary_group_outranks_the_overflow_group(self):
        qs = queries("identity_derailleur.json")
        best = min(q["priority"] for q in qs if '"RD-M360"' in q["query"])
        later = min(q["priority"] for q in qs if '"RD-M36O"' in q["query"])
        self.assertLess(best, later)


class IntentGates(unittest.TestCase):
    def intents(self, name, **over):
        return {q["intent"] for q in queries(name, **over)}

    def test_hand_tool_gets_no_fcc_and_no_schematic(self):
        for name in ("identity_derailleur.json", "identity_grinder.json", "identity_kettle.json"):
            got = self.intents(name)
            self.assertNotIn("fcc", got, name); self.assertNotIn("schematic", got, name)
            self.assertIn("parts_diagram", got); self.assertIn("patent", got)

    def test_radio_device_gets_fcc(self):
        self.assertIn("fcc", self.intents("identity_speaker.json"))

    def test_explicit_identity_hints_override_the_category_words(self):
        self.assertIn("schematic", self.intents("identity_grinder.json", electrical=True))
        self.assertNotIn("fcc", self.intents("identity_grinder.json", electrical=True))
        self.assertIn("fcc", self.intents("identity_grinder.json", radio=True))
        self.assertNotIn("schematic", self.intents("identity_drill.json", electrical=False))

    def test_gate_rule(self):
        self.assertEqual(dork.power_class({"category": "cordless drill"}), "electrical")
        self.assertEqual(dork.power_class({"category": "wireless router"}), "radio")
        self.assertEqual(dork.power_class({"category": "screwdriver"}), "none")
        self.assertEqual(dork.power_class({"category": "meat grinder"}), "none")
        self.assertEqual(dork.power_class({"category": "angle grinder"}), "electrical")
        self.assertEqual(dork.power_class({"category": "electric meat grinder"}), "electrical")


class Languages(unittest.TestCase):
    def test_swedish_queries_use_swedish_terms(self):
        sv = [q for q in queries("identity_grinder.json") if "köttkvarn" in q["query"]]
        self.assertTrue(sv)
        self.assertTrue(all('"Husqvarna"' in q["query"] for q in sv))
        self.assertTrue({q["intent"] for q in sv} >= {"service_manual", "parts_diagram"})

    def test_no_languages_means_english_only(self):
        text = " ".join(q["query"] for q in queries("identity_grinder.json", languages=[]))
        self.assertNotIn("köttkvarn", text); self.assertNotIn("reservdelar", text)

    def test_unknown_language_or_category_adds_only_known_terms(self):
        self.assertEqual(queries("identity_grinder.json", languages=["xx"]), queries("identity_grinder.json", languages=[]))
        # category not in the table: doc terms in Swedish, category stays English (never an invented translation)
        sv = [q["query"] for q in queries("identity_speaker.json", languages=["sv"]) if "reservdelar" in q["query"]]
        self.assertTrue(sv and all("bluetooth speaker" in t for t in sv))

    def test_table_is_small_and_complete(self):
        for lang, terms in dork.LANG_DOCS.items():
            self.assertRegex(lang, r"^[a-z]{2}$")
            self.assertEqual(set(terms), {"service_manual", "parts_diagram"}, lang)
            self.assertTrue(all(isinstance(t, str) and t for v in terms.values() for t in v))
        for cat, by_lang in dork.LANG_CATEGORY.items():
            self.assertEqual(cat, cat.lower())
            self.assertLessEqual(set(by_lang), set(dork.LANG_DOCS))
        self.assertLessEqual(len(dork.LANG_CATEGORY), 12)
        self.assertEqual(dork.LANG_CATEGORY["meat grinder"]["sv"], "köttkvarn")

    def test_category_lookup_by_contained_phrase(self):
        self.assertEqual(dork.category_term("bicycle rear derailleur", "de"), "Schaltwerk")
        self.assertIsNone(dork.category_term("bluetooth speaker", "de"))

    def test_no_model_with_language_still_works(self):
        qs = queries("identity_nomodel.json", languages=["de"])
        self.assertTrue(any("Ersatzteilliste" in q["query"] for q in qs))
        self.assertTrue(all(q["priority"] >= 4 for q in qs))

    def test_language_values_are_sanitized(self):
        qs = queries("identity_grinder.json", languages=['sv" site:evil.example', 5])
        self.assertFalse(any("evil" in q["query"] for q in qs))


class Fallbacks(unittest.TestCase):
    def test_no_model_falls_back_low_priority(self):
        doc = dork.build_queries(fx("identity_nomodel.json"))
        self.assertTrue(doc["queries"])
        self.assertTrue(all(q["priority"] >= 4 for q in doc["queries"]))
        self.assertTrue(all("KitchenAid" in q["query"] for q in doc["queries"]))
        self.assertFalse(any('""' in q["query"] or "None" in q["query"] for q in doc["queries"]))

    def test_refuses_gated_identity(self):
        ident = fx("identity_drill.json"); ident["confidence"] = 0.5
        with self.assertRaises(ValueError):
            dork.build_queries(ident)


class Sanitize(unittest.TestCase):
    def test_strips_quotes_and_operators(self):
        self.assertEqual(dork.sanitize('Acme" OR site:evil.example'), "Acme evil.example")

    def test_injection_cannot_add_operators(self):
        doc = dork.build_queries(fx("identity_evil.json"))
        for q in doc["queries"]:
            self.assertNotIn("site:evil", q["query"])
            self.assertNotIn(" -manual", q["query"])
            self.assertEqual(q["query"].count('"') % 2, 0)


class ToPlain(unittest.TestCase):
    def test_strips_operators(self):
        self.assertEqual(
            dork.to_plain('"GSR 12V-15" filetype:pdf ("service manual" OR "repair manual") site:bosch.com'),
            "GSR 12V-15 service manual repair manual bosch.com")


if __name__ == "__main__":
    unittest.main()
