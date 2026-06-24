# Contributing

## Project Setup

This project uses [uv](https://docs.astral.sh/uv) for various project
management tasks. This can be installed globally with `brew install uv` on mac.

### Virtual Env

`uv` will manage its own venv.

### Install Project Requirements

Sync the project requirements, with all dev dependencies:

```commandline
uv sync --dev
```

Activate the virual environment:

```commandline
source .venv/bin/activate
```

## Pre-commit

Run pre-commit install to enable the pre-commit configuration:

```commandline
pre-commit install
```

The pre-commit hooks will be run against all files during a `git commit`, or
you can run it explicitly with:

```commandline
pre-commit run --all-files
```

If for some reason, you wish to commit code that does not pass the
pre-commit checks, this can be done with:

```commandline
git commit -m "message" --no-verify
```

## Testing

Tests are run using `pytest`. Put `pytest` python modules and other resource in
the `tests/` directory.

Source the `.env.test` file prior to running tests. The app uses Pydantic BaseSettings,
but has dotenv support disabled, so the environment variables must be set.

```commandline
. .env.test
```

Run the tests:

```commandline
pytest
```

> [!IMPORTANT]
> Some test currently require localstack to be running with a
> [cirrus-geo](https://github.com/cirrus-geo/cirrus-geo) deployment setup
> inside it. See that project and its test documentation for more information
> on how to spin that up.

## Modifying Dependencies

With `uv`, adding dependencies is as simple as running `uv add`. Dev
dependencies can be added by specifying the extra flag `--dev`. Upgrade
dependencies by running `uv sync --upgrade` and optionally passing a package
name to upgrade. By default that command will upgrade all dependencies.

## Dev Server

Run the app with uvicorn. Either export the appropriate environment variables prior
to running, or append the `--env-file` flag to point to a dotenv file.

```commandline
uvicorn filmdrop.api.main:app --reload --env-file .env.test
```

With the `uvicorn` defaults, the app should be accessible at
`http://localhost:8000/v0/processing`.
