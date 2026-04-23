import textwrap

def generate_twitter_post(article, max_length=280):
    """Generate a concise version of the article for Twitter."""
    try:
        summary = textwrap.shorten(article, width=max_length, placeholder="...")
        return summary
    except Exception as e:
        return f"Error generating Twitter post: {e}"


def generate_linkedin_post(article):
    """Generate a professional version of the article for LinkedIn."""
    try:
        linkedin_post = f"{article[:300]}...\n\nRead more on our website!"
        return linkedin_post
    except Exception as e:
        return f"Error generating LinkedIn post: {e}"


def generate_medium_post(article):
    """Generate a longer, blog-style version of the article for Medium."""
    try:
        medium_post = f"# Full Article\n\n{article}\n\n---\n*Published via AI Content Repurposing Tool*"
        return medium_post
    except Exception as e:
        return f"Error generating Medium post: {e}"


def repurpose_content(article):
    """Repurpose the input article for multiple platforms."""
    try:
        if not article or not isinstance(article, str):
            raise ValueError("Input article must be a non-empty string.")
        
        content = {
            "Twitter": generate_twitter_post(article),
            "LinkedIn": generate_linkedin_post(article),
            "Medium": generate_medium_post(article)
        }
        return content
    except Exception as e:
        return {"Error": f"Failed to repurpose content: {e}"}

# Example usage
if __name__ == "__main__":
    input_article = (
        "Artificial intelligence is transforming industries by automating tasks, "
        "enhancing decision-making, and enabling new capabilities. From healthcare "
        "to finance, AI is driving innovation and efficiency."
    )
    repurposed_content = repurpose_content(input_article)
    for platform, content in repurposed_content.items():
        print(f"--- {platform} ---\n{content}\n")