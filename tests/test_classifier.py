from pathlib import Path

from music_classify.classifier import GenreClassifier
from music_classify.metadata import MetadataCache
from music_classify.models import ClassificationStatus
from music_classify.taxonomy import load_taxonomy


def test_classifier_returns_multiple_high_confidence_genres():
    taxonomy = load_taxonomy(Path("genres.yml"))
    classifier = GenreClassifier(taxonomy, auto_sync_threshold=0.72, review_threshold=0.45)
    tags = MetadataCache(Path("fixtures/metadata_cache.json")).get_tags(1001)

    decisions = classifier.classify(tags)

    assert [(item.genre, item.status) for item in decisions] == [
        ("jazz hiphop", ClassificationStatus.CLASSIFIED),
        ("downtempo", ClassificationStatus.CLASSIFIED),
    ]


def test_classifier_routes_weak_match_to_review():
    taxonomy = load_taxonomy(Path("genres.yml"))
    classifier = GenreClassifier(taxonomy, auto_sync_threshold=0.72, review_threshold=0.45)
    tags = MetadataCache(Path("fixtures/metadata_cache.json")).get_tags(1003)

    decisions = classifier.classify(tags)

    assert [(item.genre, item.status) for item in decisions] == [
        ("ambient", ClassificationStatus.REVIEW)
    ]
