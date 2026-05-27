from pathlib import Path

from music_classify.taxonomy import load_taxonomy


def test_taxonomy_has_at_least_50_genres():
    taxonomy = load_taxonomy(Path("genres.yml"))

    assert len(taxonomy.genres) >= 50


def test_alias_lookup_finds_specific_genre():
    taxonomy = load_taxonomy(Path("genres.yml"))

    matches = taxonomy.lookup_alias("jazz-hop")

    assert [genre.name for genre in matches] == ["jazz hiphop"]
