import tempfile
from pathlib import Path

import yaml

from tools.rename_project import RenameError, rename


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        (data / "projects/s1").mkdir(parents=True)
        (data / "config/applications").mkdir(parents=True)
        (data / "config/portfolios").mkdir(parents=True)
        (data / "projects/s1/acme_pay.yaml").write_text("# keep me\nkey: acme:pay\nname: Pay  # and me\n")
        (data / "projects/s1/acme_shop.yaml").write_text("key: acme:shop\nname: Shop\n")
        (data / "config/applications/app.yaml").write_text("name: App\nprojects:\n  - acme:pay\n  - 'acme:shop'\n")
        (data / "config/portfolios/pf.yaml").write_text("name: Pf\nprojects:\n- acme:shop\n")

        path, views, block = rename(data, "acme:pay", "acme:payments", r"^\S+$")
        assert path == data / "projects/s1/acme_payments.yaml" and not (data / "projects/s1/acme_pay.yaml").exists()
        assert path.read_text() == "# keep me\nkey: acme:payments\nname: Pay  # and me\n", path.read_text()
        assert views == [data / "config/applications/app.yaml"], views
        assert yaml.safe_load(views[0].read_text())["projects"] == ["acme:payments", "acme:shop"]
        assert block == 'moved {\n  from = module.project_factory.module.project["acme:pay"]\n  to   = module.project_factory.module.project["acme:payments"]\n}\n'

        rename(data, "acme:shop", "acme:shop-v2", r"^\S+$")  # quoted and unindented list items too
        assert yaml.safe_load((data / "config/applications/app.yaml").read_text())["projects"] == ["acme:payments", "acme:shop-v2"]
        assert yaml.safe_load((data / "config/portfolios/pf.yaml").read_text())["projects"] == ["acme:shop-v2"]
        for old, new in (("acme:nope", "x"),  # unknown key
                         ("acme:payments", "acme:shop-v2"),  # new key exists
                         ("acme:payments", "acme_shop-v2"),  # same file name as acme:shop-v2
                         ("acme:payments", "../x"),  # outside the team folder
                         ("acme:payments", "bad key")):  # key pattern
            try:
                rename(data, old, new, r"^\S+$")
            except RenameError:
                continue
            raise AssertionError(f"should have failed: {old} -> {new}")
        assert (data / "projects/s1/acme_payments.yaml").exists(), "a refused rename changes nothing"
        (data / "config/portfolios/flow.yaml").write_text("name: F\nprojects: [acme:payments]\n")  # flow style: not editable
        try:
            rename(data, "acme:payments", "acme:pay3", r"^\S+$")
            raise AssertionError("a flow-style list must refuse the rename")
        except RenameError:
            pass
        assert (data / "projects/s1/acme_payments.yaml").exists() and not (data / "projects/s1/acme_pay3.yaml").exists(), "nothing half-done"


if __name__ == "__main__":
    main()
