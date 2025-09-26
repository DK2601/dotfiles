import typer
from pathlib import Path
import yaml
import subprocess

app = typer.Typer(help="Automated Dev Environment Setup")

CONFIG_FILE = Path(".devsetup.yml")


class DevSetup:
    def __init__(self, config_path: Path = CONFIG_FILE, dry_run: bool = False):
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
        self.dry_run = dry_run

    def run(self):
        self.install_system_packages()
        self.setup_dotfiles()
        self.handle_secrets()
        self.setup_ide()

    def _run_cmd(self, cmd: list[str]):
        if self.dry_run:
            typer.echo(f"[dry-run] {' '.join(cmd)}")
        else:
            typer.echo(f"[exec] {' '.join(cmd)}")
            subprocess.run(cmd, check=True)

    def install_system_packages(self):
        packages = self.config.get("system", {}).get("packages", [])
        rename_map = {
        "nodejs@20": "node@20",  # brew expects node@20 instead of nodejs@20
        "postgres-client": "postgresql",  # map về gói brew chuẩn
        "yarnpkg": "yarn",  # brew gọi là yarn
        "python3": "python",  # brew gọi là python
        "pip3": "python",  # pip3 đi kèm python
        "docker-compose": "docker-compose-cli",  # brew gọi là docker-compose-cli
    }
        for pkg in packages:
            pkg = rename_map.get(pkg, pkg)
            self._run_cmd(["brew", "install", pkg])

    def setup_dotfiles(self):
        dot_cfg = self.config.get("dotfiles", {})
        repo = dot_cfg.get("repo")
        if repo:
            self._run_cmd(["git", "clone", repo, str(Path.home() / ".dotfiles")])
        for link in dot_cfg.get("symlinks", []):
            src = Path.home() / ".dotfiles" / link["source"]
            dest = Path(link["target"]).expanduser()
            self._run_cmd(["ln", "-sfn", str(src), str(dest)])

    def handle_secrets(self):
        sec_cfg = self.config.get("secrets", {}).get("age", {})
        key = sec_cfg.get("key")
        for f in sec_cfg.get("files", []):
            path = Path(f["path"])
            dest = Path(f["dest"])
            self._run_cmd(["age", "--decrypt", "-i", key, "-o", str(dest), str(path)])

    def setup_ide(self):
        ide_cfg = self.config.get("ide", {}).get("vscode", {})
        extensions = ide_cfg.get("extensions", [])

        # Nếu docker có trong system.packages → thêm extension Docker
        system_pkgs = self.config.get("system", {}).get("packages", [])
        if "docker" in system_pkgs and "ms-azuretools.vscode-docker" not in extensions:
            extensions.append("ms-azuretools.vscode-docker")

        for ext in extensions:
            if ext == "esbenp.prettier-vscode":  # bỏ qua Prettier
                typer.echo(f"[ide] Skipping excluded extension {ext}")
                continue
            self._run_cmd(["code", "--install-extension", ext])




@app.command()
def apply():
    """Thực thi full pipeline từ .devsetup.yml"""
    DevSetup().run()


@app.command()
def check():
    """Chỉ preview log (dry-run)"""
    DevSetup(dry_run=True).run()


if __name__ == "__main__":
    app()
