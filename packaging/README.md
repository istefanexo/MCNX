# Windows Package Manager (`winget`) & `Scoop` Manifests

Official packaging manifests for distributing **MCNX** cleanly through Windows package managers (free and verifiable via GitHub Releases + `SHA256SUMS.txt`).

## 1. Updating Hashes After a GitHub Release

After the GitHub Release workflow publishes `MCNX-Setup-<ver>.exe`, `MCNX-Portable-<ver>.zip`, and `SHA256SUMS.txt`:

1. Copy the SHA-256 of `MCNX-Setup-1.1.1.exe` into `packaging/winget/istefanexo.MCNX.installer.yaml` (`InstallerSha256`).
2. Copy the SHA-256 of `MCNX-Portable-1.1.1.zip` into `packaging/scoop/mcnx.json` (`architecture.64bit.hash`).

## 2. Publishing to `winget` (`microsoft/winget-pkgs`)

Validate locally and submit via `wingetcreate` or a PR to `microsoft/winget-pkgs` under `manifests/i/istefanexo/MCNX/1.1.1/`:

```powershell
winget validate --manifest .\packaging\winget
```

Once merged, users install and upgrade with:

```powershell
winget install istefanexo.MCNX
```

## 3. Publishing to `Scoop`

Install directly from this repository manifest or publish to a Scoop bucket (`scoop-extras` or a personal bucket):

```powershell
scoop install https://raw.githubusercontent.com/istefanexo/MCNX/main/packaging/scoop/mcnx.json
```
