"""Tests for the corpus ingestion pipeline.

Standard library only. Run from the repo root:
    python3 -m unittest discover -s corpus -v
"""

import json
import tempfile
import unittest
from pathlib import Path

from corpus.scripts.annotate import annotate_segment
from corpus.scripts.ingest import ingest_manifest
from corpus.scripts.normalize import normalize, split_segments
from corpus.scripts.validate import validate_corpus, validate_manifest_entry


class NormalizeTests(unittest.TestCase):
    def test_unicode_and_whitespace(self):
        out, changes = normalize("  Hello   world.\r\nSecond  line.  ")
        self.assertEqual(out, "Hello world.\nSecond line.")
        self.assertTrue(changes)

    def test_segments(self):
        self.assertEqual(
            split_segments("First sentence. Second sentence! Third?"),
            ["First sentence.", "Second sentence!", "Third?"],
        )


class AnnotateTests(unittest.TestCase):
    def _values(self, segment, category):
        return {
            a["value"]
            for a in annotate_segment(segment)
            if a["category"] == category
        }

    def test_four_phone_sentences_keep_epistemic_source_distinct(self):
        # The central event is nominally the same; the source differs.
        self.assertEqual(
            self._values("I saw him take the phone.", "source_attribution"),
            {"firsthand claimed"},
        )
        self.assertEqual(
            self._values("I heard that he took the phone.", "source_attribution"),
            {"hearsay claimed"},
        )
        self.assertEqual(
            self._values("I thought he took the phone.", "source_attribution"),
            {"inference"},
        )
        self.assertEqual(
            self._values("Someone told me he took the phone.", "source_attribution"),
            {"hearsay claimed"},
        )

    def test_heard_that_is_epistemic_not_perception(self):
        values = self._values("I heard that he took the phone.", "verb_semantics")
        self.assertIn("epistemic:heard", values)
        self.assertNotIn("perception:heard", values)

    def test_bare_heard_is_perception(self):
        values = self._values("I heard the door close.", "verb_semantics")
        self.assertIn("perception:heard", values)
        self.assertNotIn("epistemic:heard", values)

    def test_modality_word_boundaries(self):
        # Substring matching fired on life/mighty/unplanned (FP/FN eval).
        self.assertEqual(self._values("Life is different.", "modality"), set())
        self.assertEqual(self._values("The mighty river rose.", "modality"), set())
        self.assertEqual(self._values("It was unplanned.", "modality"), set())
        self.assertIn("possible", self._values("It might rain.", "modality"))
        self.assertIn("possible", self._values("It couldn't rain.", "modality"))
        self.assertIn("hypothetical", self._values("It wouldn't rain.", "modality"))

    def test_quoted_and_hypothetical_firsthand_not_firsthand(self):
        self.assertEqual(
            self._values('"I saw him leave," she said.', "source_attribution"),
            {"hearsay claimed"},
        )
        self.assertEqual(
            self._values("If I saw him tomorrow, I would ask.", "source_attribution"),
            {"unknown"},
        )
        self.assertEqual(
            self._values('"I saw him leave," Mary said.', "source_attribution"),
            {"hearsay claimed"},
        )
        self.assertEqual(
            self._values('She said, "I saw him leave."', "source_attribution"),
            {"hearsay claimed"},
        )

    def test_evidential_status_never_inferred(self):
        values = self._values("I saw him leave.", "evidential_status")
        self.assertEqual(values, {"unavailable"})

    def test_every_annotation_is_low_confidence_demo(self):
        for ann in annotate_segment("He deliberately entered the room."):
            self.assertEqual(ann["annotator_id"], "rule-based-demo")
            self.assertEqual(ann["confidence"], "low")

    def test_ongoing_tense_detected(self):
        values = self._values("She is running to the door.", "tense_aspect")
        self.assertIn("ongoing", values)

    def test_agency_actor_and_recipient(self):
        values = self._values("I saw him take the phone.", "agency")
        self.assertIn("actor", values)
        self.assertIn("recipient", values)
        self.assertIn("experiencer", values)

    def test_stylometry_is_computed_not_labelled(self):
        values = self._values("I saw him take the phone.", "stylometry")
        self.assertTrue(any(v.startswith("type_token_ratio:") for v in values))
        self.assertTrue(any(v.startswith("function_word_share:") for v in values))

    def test_deliberately_is_intent_not_certainty(self):
        values = self._values("He deliberately entered the room.", "modality")
        self.assertIn("intended", values)
        self.assertNotIn("certain", values)


class IngestTests(unittest.TestCase):
    def test_ingest_and_validate_sample_manifest(self):
        repo = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            corpus_dir = Path(tmp) / "corpus"
            (corpus_dir / "data").mkdir(parents=True)
            manifest = json.loads((repo / "corpus" / "data" / "manifest.json").read_text())
            # Point the manifest at the repo's sample texts (read-only).
            for entry in manifest:
                entry["source_path"] = str(repo / entry["source_path"])
            manifest_path = Path(tmp) / "manifest.json"
            manifest_path.write_text(json.dumps(manifest))
            # validate_corpus reads the manifest from inside the corpus dir.
            (corpus_dir / "data" / "manifest.json").write_text(json.dumps(manifest))
            records = ingest_manifest(manifest_path, corpus_dir)
            self.assertEqual(len(records), 3)
            self.assertEqual(records[1]["segment_count"], 3)
            self.assertEqual(validate_corpus(corpus_dir), [])

    def test_refuses_to_overwrite_raw_with_different_content(self):
        repo = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            corpus_dir = Path(tmp) / "corpus"
            manifest = json.loads((repo / "corpus" / "data" / "manifest.json").read_text())
            manifest = [manifest[0]]
            manifest[0]["source_path"] = str(repo / manifest[0]["source_path"])
            manifest_path = Path(tmp) / "manifest.json"
            manifest_path.write_text(json.dumps(manifest))
            ingest_manifest(manifest_path, corpus_dir)
            raw_path = corpus_dir / "data" / "raw" / "sample-baseline.txt"
            raw_path.write_text("different content", encoding="utf-8")
            with self.assertRaises(ValueError):
                ingest_manifest(manifest_path, corpus_dir)

    def test_manifest_validation(self):
        self.assertEqual(validate_manifest_entry({
            "document_id": "d1", "participant_id": "P1",
            "document_type": "baseline", "source_path": __file__,
        }), [])
        errors = validate_manifest_entry({
            "document_id": "d1", "participant_id": "P1",
            "document_type": "allegation", "source_path": __file__,
        })
        self.assertTrue(any("document_type" in e for e in errors))


class SchemaTests(unittest.TestCase):
    def test_schema_sql_has_all_tables(self):
        repo = Path(__file__).resolve().parent.parent
        sql = (repo / "corpus" / "database" / "schema.sql").read_text()
        for table in (
            "participants", "documents", "events", "versions", "segments",
            "annotations", "analysis_runs", "codebook", "audit_log",
            "analysis_run_documents",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table} (", sql)

    def test_schema_enforces_codebook_categories(self):
        repo = Path(__file__).resolve().parent.parent
        sql = (repo / "corpus" / "database" / "schema.sql").read_text()
        for category in (
            "part_of_speech", "verb_semantics", "agency", "tense_aspect",
            "modality", "source_attribution", "evidential_status",
            "narrative_structure", "stylometry", "transformation",
        ):
            self.assertIn(f"'{category}'", sql)


class ValidateCorpusTests(unittest.TestCase):
    def _ingest_into_tmp(self, tmp):
        repo = Path(__file__).resolve().parent.parent
        corpus_dir = Path(tmp) / "corpus"
        (corpus_dir / "data").mkdir(parents=True)
        manifest = json.loads((repo / "corpus" / "data" / "manifest.json").read_text())
        for entry in manifest:
            entry["source_path"] = str(repo / entry["source_path"])
        manifest_path = Path(tmp) / "manifest.json"
        manifest_path.write_text(json.dumps(manifest))
        # Copy the manifest into the corpus dir, as validate expects.
        (corpus_dir / "data" / "manifest.json").write_text(json.dumps(manifest))
        ingest_manifest(manifest_path, corpus_dir)
        return corpus_dir

    def test_validate_reads_manifest_and_catches_uningested(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus_dir = self._ingest_into_tmp(tmp)
            self.assertEqual(validate_corpus(corpus_dir), [])
            # Remove one metadata record: manifest entry now uningested.
            (corpus_dir / "data" / "metadata" / "sample-retelling.json").unlink()
            errors = validate_corpus(corpus_dir)
            self.assertTrue(any("not ingested" in e for e in errors))

    def test_validate_catches_missing_processed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus_dir = self._ingest_into_tmp(tmp)
            (corpus_dir / "data" / "processed" / "sample-baseline.txt").unlink()
            errors = validate_corpus(corpus_dir)
            self.assertTrue(any("processed file missing" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
