# Developing clippy-tracing

## Testing

`.github/workflows/ci.yml` runs these jobs on every pull request and every push to master. Each runs locally too:

- **CI:** `cargo fmt --check`, `cargo check --all-targets --all-features`, `cargo clippy --all-targets --all-features -- --deny warnings`, `RUSTDOCFLAGS='--deny warnings' cargo doc --no-deps --document-private-items --all-features` and `cargo test --all-features`. `src/main.rs` turns on `clippy::pedantic` and `clippy::restriction`, less the lints it allows. The integration tests write files to `/tmp`, so run them on Linux or macOS. CI uses the Rust in `rust-toolchain.toml`, which rustup also uses in this folder. Each Rust release can add lints, so a new one arrives as its own Dependabot pull request, where they're fixed.
- **MSRV build:** the binary and the attribute crate build with the `rust-version` in `Cargo.toml`: `cargo +1.85 build --locked`.
- **Dependencies:** `cargo deny check` checks for known vulnerabilities, licences, duplicate or wildcard versions and where crates come from, as set in `deny.toml`, and `cargo machete` for unused dependencies. `audit.yml` also checks for new advisories every week.
- **Workflows:** `actionlint` and `zizmor .` check the workflows and `dependabot.yml`. Actions are pinned to commit SHAs, which Dependabot updates. The exception is actionlint's own Docker image in `ci.yml`, pinned by digest: update it by hand with a newer tag's digest from Docker Hub.
- **Markdown:** `npx markdownlint-cli2`, with the rules and files in `.markdownlint-cli2.yaml`.

The tools install with `cargo install --locked cargo-deny cargo-machete zizmor`, and actionlint from its [releases](https://github.com/rhysd/actionlint/releases). `commitlint.yml` checks each commit message is a [conventional commit](https://www.conventionalcommits.org/), from which release-plz writes the changelogs.

## Releasing

Releases are automatic. On each push to master, the release jobs at the end of `.github/workflows/ci.yml` run once every check has passed, so nothing is published from a commit CI failed. If a file of a published crate (`clippy-tracing` or `clippy-tracing-attributes`) has changed since its last release in a commit that isn't `docs`, `ci`, `test` or `style` (`release_commits` in `release-plz.toml`), release-plz opens or updates a release pull request, which bumps the versions and adds the new commits to each crate's `CHANGELOG.md`, and turns on its auto-merge. When the pull request's checks pass, GitHub merges it, and the workflow publishes the releases to crates.io, tags them and creates GitHub releases. To hold a release back, turn off auto-merge on its pull request.

Publishing uses crates.io's trusted publishing, with no token: crates.io accepts only runs of `ci.yml` in the `release` environment, which only the `publish` job uses and the repository's settings let only `master` use. Renaming the workflow or the environment needs the trusted publishers on crates.io changed to match. If a run fails after publishing, release-plz skips the version from then on, as crates.io has it: tag the published commit and create its GitHub release by hand.

cargo-deny's advisories and yanks can fail a commit that passed when it was pushed, as they're published without any change here. So the Dependencies job fails only on errors a change adds (`scripts/deny_diff.py`, against the pull request's base or the commit before the push), and other pull requests keep merging while one is open. Releases wait for it instead: on the release pull request the CI job runs `cargo deny check` in full, and the publish job runs it again before publishing, publishing nothing while it fails. Dependabot's next daily update usually fixes it.

Dependabot opens pull requests every day for the dependencies, for releases at least a day old, and every week for the actions and the Rust in `rust-toolchain.toml`, for releases at least a week old. `dependabot-auto-merge.yml` turns on their auto-merge, so an update that passes the checks merges, and is then released as above.

GitHub starts no workflows for pushes and merges made with `GITHUB_TOKEN`, so the workflows push and merge these pull requests with a GitHub App's token instead. The repository needs, once:

- A GitHub App owned by the repository's owner, with no webhook and with read and write access to **Contents**, **Pull requests** and **Workflows**, installed on this repository.
- The App's client ID and a private key, as the secrets `BOT_CLIENT_ID` and `BOT_PRIVATE_KEY`, under both **Settings → Secrets and variables → Actions** and **→ Dependabot**. A run that Dependabot starts can only read Dependabot secrets.
- A master ruleset that allows rebase merges and requires the checks of `ci.yml` and `commitlint.yml`.
- An environment `release` (**Settings → Environments**) whose deployment branches are only `master`.
- crates.io trusted publishing for `ci.yml` in this repository, in the environment `release`, for both `clippy-tracing` and `clippy-tracing-attributes`.
