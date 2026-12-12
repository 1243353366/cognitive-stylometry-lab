-- Allegation linguistics: research corpus + provenance database.
-- PostgreSQL 14+.
--
-- Design: the corpus text lives in ordinary UTF-8 files (see
-- corpus/data/); this database records provenance, annotations, and
-- analysis. Participant identity information belongs in a separate,
-- access-restricted system, never here. Pseudonymization does not
-- guarantee anonymity.
--
-- This file is not executed by the repo's test suite (no PostgreSQL
-- server is assumed); the tests check it statically. It was executed
-- against PostgreSQL 16.2 on 2026-12-08 (all 10 tables created, and
-- a second run succeeded; IF NOT EXISTS makes re-running safe, but
-- changed definitions are not applied). To apply:
--   psql -d allegation_linguistics -f corpus/database/schema.sql

BEGIN;

CREATE TABLE IF NOT EXISTS participants (
    participant_id TEXT PRIMARY KEY,
    consent_status TEXT NOT NULL CHECK (consent_status IN ('granted', 'withdrawn', 'pending')),
    consent_scope TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'en',
    cohort TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL DEFAULT '',
    event_date_precision TEXT NOT NULL DEFAULT 'unknown'
    CHECK (event_date_precision IN ('exact', 'day', 'month', 'year', 'unknown'))
);

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    participant_id TEXT NOT NULL REFERENCES participants (participant_id),
    event_id TEXT REFERENCES events (event_id),
    document_type TEXT NOT NULL DEFAULT ''
    CHECK (document_type IN ('baseline', 'first_account', 'retelling', 'transformation', 'other')),
    genre TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'en',
    source_category TEXT NOT NULL DEFAULT 'unknown'
    CHECK (source_category IN ('firsthand', 'hearsay', 'inference', 'mixed', 'unknown')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS versions (
    version_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents (document_id),
    parent_version_id TEXT REFERENCES versions (version_id),
    transformation_type TEXT NOT NULL DEFAULT 'original'
    CHECK (transformation_type IN ('original', 'translation', 'paraphrase', 'revision', 'retelling')),
    raw_path TEXT NOT NULL,
    processed_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS segments (
    segment_id TEXT PRIMARY KEY,
    version_id TEXT NOT NULL REFERENCES versions (version_id),
    sequence_number INTEGER NOT NULL CHECK (sequence_number >= 0),
    text TEXT NOT NULL,
    UNIQUE (version_id, sequence_number)
);

CREATE TABLE IF NOT EXISTS annotations (
    annotation_id TEXT PRIMARY KEY,
    segment_id TEXT NOT NULL REFERENCES segments (segment_id),
    -- Enforced against the codebook layers, so the database
    -- rejects an off-codebook category instead of silently storing it.
    category TEXT NOT NULL CHECK (category IN (
        'part_of_speech', 'verb_semantics', 'agency', 'tense_aspect',
        'modality', 'source_attribution', 'evidential_status',
        'narrative_structure', 'stylometry', 'transformation',
        'clause_mood', 'directive_verb', 'structure',
        'verb_abstraction', 'pronoun_reference'
    )),
    value TEXT NOT NULL,
    annotator_id TEXT NOT NULL DEFAULT 'rule-based-demo',
    confidence TEXT NOT NULL DEFAULT 'low'
    CHECK (confidence IN ('low', 'medium', 'high')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS analysis_runs (
    run_id TEXT PRIMARY KEY,
    tool_version TEXT NOT NULL DEFAULT '',
    model_version TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Ties a run to the documents it analyzed. Without this, run
-- results float free of what was actually run.
CREATE TABLE IF NOT EXISTS analysis_run_documents (
    run_id TEXT NOT NULL REFERENCES analysis_runs (run_id),
    document_id TEXT NOT NULL REFERENCES documents (document_id),
    PRIMARY KEY (run_id, document_id)
);

CREATE TABLE IF NOT EXISTS codebook (
    category TEXT NOT NULL,
    value TEXT NOT NULL,
    definition TEXT NOT NULL DEFAULT '',
    inclusion_rules TEXT NOT NULL DEFAULT '',
    exclusion_rules TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (category, value)
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    record_id TEXT NOT NULL,
    table_name TEXT NOT NULL,
    change_type TEXT NOT NULL CHECK (change_type IN ('insert', 'update', 'delete')),
    reason TEXT NOT NULL DEFAULT '',
    changed_by TEXT NOT NULL DEFAULT '',
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_documents_participant ON documents (participant_id);
CREATE INDEX IF NOT EXISTS idx_documents_event ON documents (event_id);
CREATE INDEX IF NOT EXISTS idx_versions_document ON versions (document_id);
CREATE INDEX IF NOT EXISTS idx_segments_version ON segments (version_id);
CREATE INDEX IF NOT EXISTS idx_annotations_segment ON annotations (segment_id);
CREATE INDEX IF NOT EXISTS idx_annotations_category ON annotations (category, value);
CREATE INDEX IF NOT EXISTS idx_run_documents_document ON analysis_run_documents (document_id);
CREATE INDEX IF NOT EXISTS idx_audit_record ON audit_log (table_name, record_id);

COMMIT;
