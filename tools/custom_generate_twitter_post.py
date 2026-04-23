"""
Custom tool: generate_twitter_post
Description: Generates a shortened version of an article suitable for a Twitter post.
Created by Nova: 2026-04-22 13:16 UTC
"""

def run(arg: str) -> str:
    import textwrap
    try:
        def generate_twitter_post(article, max_length=280):
            summary = textwrap.shorten(article, width=max_length, placeholder='...')
            return summary
        article = arg
        return generate_twitter_post(article)
    except Exception as e:
        return f'Error: {str(e)}'