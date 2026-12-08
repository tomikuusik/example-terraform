import tempfile
from pathlib import Path

from tools.folders import stale
from tools.lib.hcl import modules
from tools.lib.projects import append, moved_block
from tools.rename_project import RenameError, key_patterns, rename

ANY = {"main": r"^\S+$"}


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        data = root / "data"
        for d in ("projects/s1", "applications", "portfolios"):
            (data / d).mkdir(parents=True)
        s1 = data / "projects/s1"
        (s1 / "acme_pay.tf").write_text('module "acme_pay" {\n  key  = "acme:pay"\n  name = "Pay"\n  tags = local.team.tags\n}\n')
        (s1 / "acme_shop.tf").write_text('module "acme_shop" {\n  key  = "acme:shop"\n  name = "Shop"\n}\n')
        (data / "applications/app.tf").write_text(
            'module "app" {\n  key      = "app"\n  projects = [var.projects["acme:pay"], var.projects["acme:shop"]]\n}\n')
        (data / "portfolios/pf.tf").write_text('module "pf" {\n  key      = "pf"\n  projects = [var.projects["acme:shop"]]\n}\n')

        path, views, moved = rename(root, "acme:pay", "acme:payments", ANY)
        assert path == s1 / "acme_payments.tf" and not (s1 / "acme_pay.tf").exists()
        assert modules(s1)["acme_payments"] == {"key": "acme:payments", "name": "Pay", "tags": "${local.team.tags}"}, "references kept"
        assert views == [data / "applications/app.tf"], views
        assert moved == s1 / "moved.tf" and moved.read_text() == moved_block("module.acme_pay", "module.acme_payments")
        assert not stale(root), "outputs.tf follows the new key"

        rename(root, "acme:shop", "acme:shop-v2", ANY)
        assert modules(data / "applications")["app"]["projects"] == ['${var.projects["acme:payments"]}', '${var.projects["acme:shop-v2"]}']
        assert modules(data / "portfolios")["pf"]["projects"] == ['${var.projects["acme:shop-v2"]}']
        before = sorted(p.name for p in s1.iterdir())
        for old, new, patterns in (("acme:nope", "x", ANY),
                                   ("acme:payments", "acme:shop-v2", ANY),
                                   ("acme:payments", "../x", ANY),
                                   ("acme:payments", "bad key", ANY),
                                   ("acme:payments", "acme:pay4", ANY | {"prod": r"^acme:[a-z]+$"})):
            try:
                rename(root, old, new, patterns)
            except RenameError:
                continue
            raise AssertionError(f"should have failed: {old} -> {new}")
        assert sorted(p.name for p in s1.iterdir()) == before, "a refused rename changes nothing"

        rename(root, "acme:payments", "acme:pay", ANY)
        assert moved.read_text() == moved_block("module.acme_shop", "module.acme_shop_v2") + "\n" + moved_block("module.acme_payments", "module.acme_pay"), \
            "a rename back drops the earlier block: module.acme_pay is in the configuration again"

        repo = root / "repo"
        for env in ("main", "prod", "example"):
            (repo / f"environments/{env}").mkdir(parents=True)
            (repo / f"environments/{env}/main.tf").write_text("")
        (repo / "environments/base.tfvars.json").write_text('{"project_key_pattern": "^b$"}')
        (repo / "environments/prod/terraform.auto.tfvars.json").write_text('{"project_key_pattern": "^p$"}')
        (repo / "environments/example/terraform.auto.tfvars.json").write_text('{"project_key_pattern": "^e$"}')
        assert key_patterns(repo) == {"main": "^b$", "prod": "^p$"}, "base, an environment's own over it, example skipped"
        (repo / "environments/base.tfvars.json").unlink()
        assert key_patterns(repo)["main"] == "^[A-Za-z0-9_.:-]+$", "the roots' default"

        chain = root / "chain.tf"
        for old, new in (("a", "b"), ("b", "c"), ("c", "b")):
            append(chain, moved_block(old, new))
        assert chain.read_text() == moved_block("a", "c") + "\n" + moved_block("c", "b"), chain.read_text()


if __name__ == "__main__":
    main()
