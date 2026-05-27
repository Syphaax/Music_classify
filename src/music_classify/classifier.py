from collections import defaultdict

from music_classify.models import ClassificationStatus, GenreDecision, SourceTag
from music_classify.taxonomy import Taxonomy


class GenreClassifier:
    def __init__(self, taxonomy: Taxonomy, auto_sync_threshold: float, review_threshold: float):
        self.taxonomy = taxonomy
        self.auto_sync_threshold = auto_sync_threshold
        self.review_threshold = review_threshold

    def classify(self, source_tags: list[SourceTag]) -> list[GenreDecision]:
        scores: dict[str, float] = defaultdict(float)
        reasons: dict[str, list[str]] = defaultdict(list)

        for tag in source_tags:
            for genre in self.taxonomy.lookup_alias(tag.tag):
                contribution = self._score_tag(tag)
                scores[genre.name] += contribution
                reasons[genre.name].append(
                    f"{tag.source}:{tag.scope}:{tag.tag} contributed {contribution:.2f}"
                )

        decisions = [
            GenreDecision(
                genre=genre,
                score=min(score, 1.0),
                status=self._status_for(min(score, 1.0)),
                reasons=tuple(reasons[genre]),
            )
            for genre, score in scores.items()
            if score >= self.review_threshold
        ]
        return sorted(decisions, key=lambda item: (-item.score, item.genre))

    def _score_tag(self, tag: SourceTag) -> float:
        scope_multiplier = {
            "track": 0.82,
            "album": 0.68,
            "artist": 0.48,
        }.get(tag.scope, 0.40)
        return tag.weight * scope_multiplier

    def _status_for(self, score: float) -> ClassificationStatus:
        if score >= self.auto_sync_threshold:
            return ClassificationStatus.CLASSIFIED
        return ClassificationStatus.REVIEW
