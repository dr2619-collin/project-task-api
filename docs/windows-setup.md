# Windows setup

Use **Windows Terminal with a PowerShell tab** for all commands in this guide.

## 1. Open Windows Terminal

1. Open the Windows **Start** menu.
2. Search for **Terminal** and open **Windows Terminal**.
3. Confirm that the active tab is labeled **PowerShell**. If it is not, select the arrow next to the **+** button and choose **PowerShell**.

<img src="images/windows-terminal-powershell-dropdown.png" alt="Windows Terminal dropdown with PowerShell selected" width="700">

*The exact appearance may vary depending on the installed Windows Terminal version.*

Check your current folder:

```powershell
pwd
```

It should be your user folder, similar to `C:\Users\StudentName`. If it shows another location, such as `C:\Windows\System32`, move to your user folder:

```powershell
cd $HOME
```

## 2. Check Git

```powershell
git --version
```

If Windows reports that `git` is not recognized, download and install [Git for Windows](https://git-scm.com/install/windows). **Close and reopen Windows Terminal** after the installation, then run `git --version` again before continuing.

## 3. Install uv

Run this command in the PowerShell tab:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Close and reopen Windows Terminal**, then verify the installation:

```powershell
uv --version
```

## 4. Clone the project (skip if already done)

If you have not already cloned the repository, run:

```powershell
cd $HOME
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

1. Follow Docker's official [Windows installation instructions](https://docs.docker.com/desktop/setup/install/windows-install/).
2. Use the recommended WSL 2 backend when the installer asks. Docker Desktop
   may prompt you to enable or update WSL 2.
3. Start **Docker Desktop** from the Start menu and wait until it reports that
   the engine is running. Testcontainers uses Linux containers, which are the
   Docker Desktop default.
4. Open a new PowerShell tab and verify that both the Docker client and engine
   are available:

```powershell
docker version
```

When Docker is running, use `uv run pytest` from the project folder to run the
full test suite.
