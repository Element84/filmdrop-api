#!/usr/bin/env python3
"""
Generate OpenAPI schema JSON file for the FilmDrop API.

This script imports the FastAPI app and exports its OpenAPI schema to a JSON file.
"""

import json
import os
import sys
import tempfile

from pathlib import Path

# Add src to path so we can import the app
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))

from filmdrop.api.app import get_app


def generate_openapi_schema(output_path: str = 'openapi.json') -> None:
    """
    Generate and save the OpenAPI schema to a JSON file.

    Args:
        output_path: Path where the OpenAPI schema JSON will be saved
    """
    # Validate output path to prevent path traversal
    base_dir = Path(__file__).parent.parent.resolve()
    output_file = (base_dir / output_path).resolve()

    # Ensure the resolved path is within the project directory
    if not output_file.is_relative_to(base_dir):
        msg = f'Output path must be within the project directory: {output_path}'
        raise ValueError(msg)

    # Ensure the file has a .json extension
    if output_file.suffix != '.json':
        msg = 'Output file must have a .json extension'
        raise ValueError(msg)

    # Create a minimal config file for schema generation
    minimal_config = {
        'meta': {
            'config_version': 0,
            'aws_region': 'eu-west-1',
        },
        'deployments': {},
    }
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json') as f:
        json.dump(minimal_config, f)
        f.flush()
        os.environ['FILMDROP_API_CONFIG_FILE'] = f.name

        # Create the FastAPI app instance
        app = get_app()

        # Get the OpenAPI schema
        openapi_schema = app.openapi()

        # Write to file
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with output_file.open('w') as out:
            json.dump(openapi_schema, out, indent=2)

        print(f'OpenAPI schema saved to {output_file}')


if __name__ == '__main__':
    output = sys.argv[1] if len(sys.argv) > 1 else 'openapi.json'
    generate_openapi_schema(output)
