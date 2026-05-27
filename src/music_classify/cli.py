import argparse
from pathlib import Path

from music_classify.adapters.base import NeteaseAdapter
from music_classify.adapters.fixture import FixtureNeteaseAdapter
from music_classify.adapters.netease_http import HttpNeteaseAdapter
from music_classify.classifier import GenreClassifier
from music_classify.config import AppConfig, load_config
from music_classify.metadata import MetadataCache
from music_classify.netease_http import NeteaseHttpClient
from music_classify.pipeline import DryRunPipeline
from music_classify.report import render_dry_run_report
from music_classify.state import StateStore
from music_classify.taxonomy import load_taxonomy


def build_adapter(config: AppConfig) -> NeteaseAdapter:
    if config.adapter_mode == "fixture":
        return FixtureNeteaseAdapter(config.liked_fixture_path)
    if config.adapter_mode == "netease_http":
        return HttpNeteaseAdapter(
            NeteaseHttpClient(
                config.netease_base_url,
                timeout_seconds=config.netease_request_timeout_seconds,
            )
        )
    raise ValueError(f"Unsupported adapter mode: {config.adapter_mode}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="music-classify")
    subparsers = parser.add_subparsers(dest="command", required=True)
    dry_run = subparsers.add_parser("dry-run")
    dry_run.add_argument("--config", type=Path, default=Path("config.example.yml"))
    args = parser.parse_args()

    if args.command == "dry-run":
        config = load_config(args.config)
        taxonomy = load_taxonomy(config.taxonomy_path)
        pipeline = DryRunPipeline(
            adapter=build_adapter(config),
            store=StateStore(config.database_path),
            metadata=MetadataCache(config.metadata_cache_path),
            classifier=GenreClassifier(
                taxonomy,
                auto_sync_threshold=config.auto_sync_threshold,
                review_threshold=config.review_threshold,
            ),
        )
        print(render_dry_run_report(pipeline.run()))


if __name__ == "__main__":
    main()
