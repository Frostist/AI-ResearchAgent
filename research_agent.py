
import os
import google.generativeai as genai
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import shutil
import re

# Get the research topic from the environment variable
research_topic = os.environ.get("RESEARCH_TOPIC")

# Configure the Gemini API key
gemini_api_key = os.environ.get("GEMINI_API_KEY")
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY environment variable not set.")
genai.configure(api_key=gemini_api_key)

def find_websites(topic):
    """Uses Gemini Pro to find relevant websites for a given topic."""
    model = genai.GenerativeModel('gemini-2.5-pro')
    prompt = f"List 3 reputable websites for {topic} news. Please provide the URLs in a comma-separated list, and nothing else."
    response = model.generate_content(prompt)
    return response.text.strip().split(",")

def scrape_website(url):
    """Scrapes the content of a given website."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()  # Raise an exception for bad status codes
        soup = BeautifulSoup(response.content, "html.parser")
        main_content = soup.find('main') or soup.find('article') or soup.body
        if main_content:
            return main_content.get_text(separator='\n', strip=True)
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error scraping {url}: {e}")
        return None

def summarize_text(text, topic):
    """Uses Gemini Pro to summarize a given text."""
    model = genai.GenerativeModel('gemini-2.5-pro')
    prompt = f"Summarize the key findings from the following text about {topic}. Please provide a concise summary in Markdown format:\n\n{text}"
    response = model.generate_content(prompt)
    return response.text.strip()

def update_readme_counter():
    """Updates the execution counter in README.md"""
    readme_path = "README.md"
    
    try:
        # Read the current README
        with open(readme_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Find the current counter value
        counter_match = re.search(r'\*\*Total Research Runs:\*\* (\d+)', content)
        if counter_match:
            current_count = int(counter_match.group(1))
            new_count = current_count + 1
        else:
            # If no counter found, start at 1
            new_count = 1
        
        # Update the counter in the content
        updated_content = re.sub(
            r'\*\*Total Research Runs:\*\* \d+',
            f'**Total Research Runs:** {new_count}',
            content
        )
        
        # Write the updated content back
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(updated_content)
        
        print(f"Updated README counter to {new_count}")
        return new_count
        
    except Exception as e:
        print(f"Error updating README counter: {e}")
        return None

def main():
    """Main function to run the research agent."""
    if not research_topic:
        print("RESEARCH_TOPIC environment variable not set.")
        return

    # Update the README counter
    print("Updating execution counter...")
    update_readme_counter()

    print(f"Researching {research_topic}...")
    websites = find_websites(research_topic)
    print(f"Found websites: {websites}")

    all_content = ""
    for url in websites:
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            print(f"Skipping invalid URL: {url}")
            continue
        content = scrape_website(url)
        if content:
            all_content += f"## Source: {url}\n\n{content}\n\n---\n\n"

    output_file = os.getenv('GITHUB_OUTPUT')
    file_path_to_set = ""

    if all_content:
        print("Summarizing content...")
        summary = summarize_text(all_content, research_topic)
        
        # Create research directory if it doesn't exist
        if not os.path.exists("research"):
            os.makedirs("research")

        # Generate filename with date for historical archive
        today = datetime.now().strftime("%d-%m-%Y")
        historical_file_name = f"research-doc-{today}.md"
        historical_file_path = os.path.join("research", historical_file_name)

        with open(historical_file_path, "w", encoding="utf-8") as f:
            f.write(f"# Research on {research_topic}\n\n")
            f.write(summary)
        print(f"Historical research saved to {historical_file_path}")

        # Create/overwrite the main research.md for a stable link
        stable_file_path = "research.md"
        shutil.copy(historical_file_path, stable_file_path)
        print(f"Stable research file updated: {stable_file_path}")

        # Set output to the stable file path for the commit step
        file_path_to_set = stable_file_path
    else:
        print("No content scraped.")

    if output_file:
        with open(output_file, "a") as f:
            # We still pass the specific historical file to the output if needed,
            # but the primary goal is the stable link.
            f.write(f"file_path={historical_file_path}\n")

if __name__ == "__main__":
    main()
