from dataclasses import dataclass

from music_classify.adapters.base import NeteaseAdapter
from music_classify.classifier import GenreClassifier
from music_classify.metadata import MetadataCache
from music_classify.models import ClassificationStatus, GenreDecision, Song
from music_classify.state import StateStore


@dataclass(frozen=True)
class PlannedPlaylistAddition:
    song: Song
    decision: GenreDecision


@dataclass(frozen=True)
class DryRunResult:
    new_song_count: int
    auto_sync_items: tuple[PlannedPlaylistAddition, ...]
    review_items: tuple[PlannedPlaylistAddition, ...]


class DryRunPipeline:
    def __init__(
        self,
        adapter: NeteaseAdapter,
        store: StateStore,
        metadata: MetadataCache,
        classifier: GenreClassifier,
    ):
        self.adapter = adapter
        self.store = store
        self.metadata = metadata
        self.classifier = classifier

    def run(self) -> DryRunResult:
        self.store.initialize()
        liked_songs = self.adapter.fetch_liked_songs()
        new_songs = self.store.insert_new_liked_songs(liked_songs)

        auto_sync: list[PlannedPlaylistAddition] = []
        review: list[PlannedPlaylistAddition] = []

        for song in new_songs:
            decisions = self.classifier.classify(self.metadata.get_tags(song.netease_id))
            for decision in decisions:
                item = PlannedPlaylistAddition(song=song, decision=decision)
                if decision.status == ClassificationStatus.CLASSIFIED:
                    auto_sync.append(item)
                else:
                    review.append(item)

        return DryRunResult(
            new_song_count=len(new_songs),
            auto_sync_items=tuple(auto_sync),
            review_items=tuple(review),
        )
