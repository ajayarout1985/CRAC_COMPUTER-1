# Local Windows installer

This folder creates a user-scoped Windows setup executable without changing
the existing Angular or FastAPI runtime configuration.

## Requirements

- Windows with the built-in IExpress utility
- Node.js and npm on the build machine
- Python 3.12+ and internet access on the machine running the installer

The setup executable installs the production Angular build and backend under
`%LOCALAPPDATA%\CRAC COMPUTER`. On first install it creates a dedicated Python
virtual environment, downloads the pinned backend packages, and applies
database migrations. The SQLite database, generated secret key, logs, and
local storage are kept in the install folder's `data` directory and are not
included in refreshed setup executables.

## Build or refresh the setup executable

From the repository root:

```powershell
.\installer\Refresh-Installer.ps1
```

The output is `installer\dist\CRACComputerSetup.exe`. The script reuses the
existing frontend dependencies, running `npm ci` only if they are missing.
To explicitly restore the pinned frontend dependencies:

```powershell
.\installer\Refresh-Installer.ps1 -RestoreFrontendDependencies
```

To rebuild automatically after relevant frontend, backend, migration, or
installer source changes, leave this running:

```powershell
.\installer\Watch-And-Refresh.ps1
```

The watcher debounces saves, excludes generated output and local data, and
keeps watching if a build fails. A failed refresh leaves the previous EXE in
place. Add `-RestoreFrontendDependencies` if dependency manifests changed.

## Install and run

Run `CRACComputerSetup.exe` as the current Windows user; administrator rights
are not required. The installer picks available loopback ports and stores
them in `data\local-ports.json`, avoiding collisions with other local apps.
It creates Start Menu and desktop shortcuts. Use **Create administrator
account** from the Start Menu to bootstrap the first super-admin, then start
the app from the desktop shortcut. The website and API bind only to
`127.0.0.1`. Setup errors are shown and written to
`data\logs\installer.log`. Use **Stop-CRAC.ps1** from the install folder to
stop its background services.

The generated `.env` and database are local application state. Keep them out
of source control and make backups before reinstalling or refreshing an
installed copy.
