"""
Custom tool: github_push_retry
Description: Retries GitHub push operation after handling common failures.
Created by Nova: 2026-04-22 23:48 UTC
"""

def run(arg):
    import requests
    from github import Github
    
    repo = arg['repo']
    files = arg['files']
    commit_message = arg.get('commit_message', 'Initial commit')
    token = os.getenv('GITHUB_TOKEN')
    g = Github(token)
    repository = g.get_repo(repo)
    
    for filename, content in files.items():
        try:
            repository.create_file(filename, commit_message, content)
        except Exception as e:
            print(f'Error: {e}')
            return f'Failed to push file {filename}'
    return 'Files pushed successfully'