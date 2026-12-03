# macOS setup

Use the **Terminal** application for all commands in this guide.

## 1. Open Terminal

1. Press `Command+Space` to open Spotlight Search.
2. Search for **Terminal** and open it.

Check your current folder:

```bash
pwd
```

It should be your user folder, similar to `/Users/StudentName`. If it shows another location, move to your user folder:

```bash
cd "$HOME"
```

## 2. Check Git

```bash
git --version
```

If Git is not installed, follow the instructions on the [Git for macOS installation page](https://git-scm.com/install/mac). **Close and reopen Terminal** after the installation, then run `git --version` again before continuing.

## 3. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Close and reopen Terminal**, then verify the installation:

```bash
uv --version
```

## 4. Clone the project (skip if already done)

If you have not already cloned the repository, run:

```bash
cd "$HOME"
git clone https://github.com/dr2619-collin/project-task-api.git
cd project-task-api
git switch module-12
```

If the project is already cloned, skip these commands and open a terminal in
the existing `project-task-api` folder.

## 5. Install Docker Desktop

Docker Desktop runs the API and PostgreSQL together with Docker Compose. It is
also used by the PostgreSQL integration and conformance tests. The Compose
database is stored in a named volume; Testcontainers creates a separate,
temporary PostgreSQL container for tests. You do not need to install
PostgreSQL separately.

1. Follow Docker's official [macOS installation instructions](https://docs.docker.com/desktop/setup/install/mac-install/). Download the installer that matches your Mac: Apple silicon or Intel.
2. Open **Docker Desktop** from the Applications folder and complete its first-run setup.
3. Wait until Docker Desktop reports that the engine is running, then open a
   new Terminal window and verify that both the Docker client and engine are
   available:

```bash
docker version
```

When Docker is running, use `uv run pytest` from the project folder to run the
full test suite.
