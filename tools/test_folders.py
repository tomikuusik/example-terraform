import tempfile
from pathlib import Path

from tools.folders import all_files


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for d in ("data/quality_gates", "data/quality_profiles", "data/applications", "data/portfolios", "data/projects/s1",
                  "data/projects/_cleanup", "environments/main", "environments/test/projects/own"):
            (root / d).mkdir(parents=True)
        (root / "data/quality_gates/strict.tf").write_text('module "strict" {\n  name = "Strict"\n}\n')
        (root / "data/projects/s1/acme_a.tf").write_text('module "acme_a" {\n  key  = "acme:a"\n  tags = var.t\n}\n')
        (root / "data/projects/s1/_team.tf").write_text('locals {\n  team = {}\n}\n')
        (root / "environments/test/projects/own/t_x.tf").write_text('module "t_x" {\n  key = "t:x"\n}\n')
        (root / "data/applications/app.tf").write_text('module "app_1" {\n  key = "app:1"\n}\n')
        f = all_files(root)

        assert "  value = {\n    strict = module.strict\n  }\n" in f["data/quality_gates/outputs.tf"], f["data/quality_gates/outputs.tf"]
        assert "value       = {}" in f["data/quality_profiles/outputs.tf"], "an empty folder still has its outputs"
        assert '"app:1" = module.app_1.key' in f["data/applications/outputs.tf"] and 'variable "projects"' in f["data/applications/variables.tf"]
        assert 'variable "applications"' in f["data/portfolios/variables.tf"]
        s1 = f["data/projects/s1/outputs.tf"]
        assert '"acme:a" = module.acme_a.key' in s1 and '"acme:a" = module.acme_a.resolved' in s1, s1
        assert 'variable "conventions"' in f["data/projects/s1/variables.tf"] and "jdamata/sonarqube" in f["data/projects/s1/terraform.tf"]
        assert '"t:x" = module.t_x.key' in f["environments/test/projects/own/outputs.tf"], "an environment's own team folder"

        teams = f["environments/main/teams.tf"]
        assert 'module "team__cleanup"' in teams and 'module "team_s1" {\n  source      = "../../data/projects/s1"\n  depends_on  = [module.platform]\n' in teams
        assert "  projects = merge(module.team__cleanup.projects, module.team_s1.projects)\n" in teams, teams
        assert "environments/test/teams.tf" not in f and "own" not in teams, "other environments call their folders themselves"

        (root / "data/projects/s1/bad.tf").write_text('module "bad" {\n  name = "x"\n}\n')
        try:
            all_files(root)
            raise AssertionError("a project module without key must be refused")
        except ValueError as e:
            assert "module bad has no key" in str(e), e


if __name__ == "__main__":
    main()
