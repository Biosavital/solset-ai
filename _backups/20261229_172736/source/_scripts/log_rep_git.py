import subprocess
from collections import Counter

def get_git_report(repo_path="d:\solset-ir", since="30 days ago"):
    # Format: Short Hash | Author Name | ISO Date | Subject
    cmd = [
        "git", "-C", repo_path, "--no-pager", "log",
        f"--since={since}",
        "--pretty=format:%h\x1f%an\x1f%ad\x1f%s",
        "--date=short"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    lines = result.stdout.strip().splitlines()
    
    commits = []
    for line in lines:
        if line:
            commit_hash, author, date, subject = line.split("\x1f", 3)
            commits.append({
                "hash": commit_hash,
                "author": author,
                "date": date,
                "subject": subject
            })
    return commits

# Example usage: Generate a summary report
commits = get_git_report(since="2026-01-01")
author_counts = Counter(c["author"] for c in commits)

print(f"Total Commits: {len(commits)}\n")
print("Commits by Author:")
for author, count in author_counts.most_common():
    print(f"  - {author}: {count}")

print("\nRecent Changes:")
for c in commits[:10]:
    print(f"  [{c['date']}] {c['hash']} - {c['subject']} ({c['author']})")
