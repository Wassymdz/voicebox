from mobile_bridge.storage.ownership import OwnershipStore


def test_generation_ownership_is_persisted(tmp_path):
    db_path = tmp_path / "bridge.sqlite3"
    store = OwnershipStore(str(db_path))
    store.add_generation("gen-1", "subject-a", "profile-1", "fr")
    assert store.owns_generation("gen-1", "subject-a")
    assert not store.owns_generation("gen-1", "subject-b")


def test_generation_ownership_survives_store_reopen(tmp_path):
    db_path = tmp_path / "bridge.sqlite3"
    OwnershipStore(str(db_path)).add_generation("gen-2", "subject-a", "profile-2", "ar")
    reopened = OwnershipStore(str(db_path))
    assert reopened.owns_generation("gen-2", "subject-a")
