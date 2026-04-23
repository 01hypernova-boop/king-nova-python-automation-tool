"""
Custom tool: create_directory_and_file
Description: Creates a directory and writes an empty file to it.
Created by Nova: 2026-04-22 23:29 UTC
"""

def run(arg: str) -> str:
    import os
    try:
        dir_path, file_path = arg.split('|')
        os.makedirs(dir_path, exist_ok=True)
        with open(file_path, 'w') as f:
            pass
        return f'Directory and file created successfully.'
    except Exception as e:
        return f'Error: {str(e)}'