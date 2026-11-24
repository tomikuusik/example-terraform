import tempfile
from pathlib import Path

import yaml

from tools.lib.projects import append, moved_block
from tools.rename_project import RenameError, rename


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        (data / "projects/s1").mkdir(parents=True)
        (data / "applications").mkdir(parents=True)
        (data / "portfolios").mkdir(parents=True)
        (data / "projects/s1/acme_pay.yaml").write_text("# keep me\nkey: acme:pay\nname: Pay  # and me\n")
        (data / "projects/s1/acme_shop.yaml").write_text("key: acme:shop\nname: Shop\n")
        (data / "applications/app.yaml").write_text("name: App\nprojects:\n  - acme:pay\n  - 'acme:shop'\n")
        (data / "portfolios/pf.yaml").write_text("name: Pf\nprojects:\n- acme:shop\n")

        path, views, block = rename(data, "acme:pay", "acme:payments", r"^\S+$")
        assert path == data / "projects/s1/acme_payments.yaml" and not (data / "projects/s1/acme_pay.yaml").exists()
        assert path.read_text() == "# keep me\nkey: acme:payments\nname: Pay  # and me\n", path.read_text()
        assert views == [data / "applications/app.yaml"], views
        assert yaml.safe_load(views[0].read_text())["projects"] == ["acme:payments", "acme:shop"]
        assert block == 'moved {\n  from = module.project["acme:pay"]\n  to   = module.project["acme:payments"]\n}\n'

        rename(data, "acme:shop", "acme:shop-v2", r"^\S+$")
        assert yaml.safe_load((data / "applications/app.yaml").read_text())["projects"] == ["acme:payments", "acme:shop-v2"]
        assert yaml.safe_load((data / "portfolios/pf.yaml").read_text())["projects"] == ["acme:shop-v2"]
        for old, new in (("acme:nope", "x"),
                         ("acme:payments", "acme:shop-v2"),
                         ("acme:payments", "acme_shop-v2"),
                         ("acme:payments", "../x"),
                         ("acme:payments", "bad key")):
            try:
                rename(data, old, new, r"^\S+$")
            except RenameError:
                continue
            raise AssertionError(f"should have failed: {old} -> {new}")
        assert (data / "projects/s1/acme_payments.yaml").exists(), "a refused rename changes nothing"
        (data / "portfolios/flow.yaml").write_text("name: F\nprojects: [acme:payments]\n")
        try:
            rename(data, "acme:payments", "acme:pay3", r"^\S+$")
            raise AssertionError("a flow-style list must refuse the rename")
        except RenameError:
            pass
        assert (data / "projects/s1/acme_payments.yaml").exists() and not (data / "projects/s1/acme_pay3.yaml").exists(), "nothing half-done"

        moved = data / "moved.tf"
        append(moved, moved_block("a", "b"))
        append(moved, moved_block("c", "d"))
        append(moved, moved_block("b", "a"))
        assert moved.read_text() == moved_block("c", "d") + "\n" + moved_block("b", "a"), moved.read_text()

        chain = data / "chain.tf"
        for old, new in (("a", "b"), ("b", "c"), ("c", "b")):
            append(chain, moved_block(old, new))
        assert chain.read_text() == moved_block("a", "c") + "\n" + moved_block("c", "b"), chain.read_text()


if __name__ == "__main__":
    main()
