#!/usr/bin/env python3

import os
import sys
import git
import json
from git.exc import InvalidGitRepositoryError, GitCommandError

def ensure_dir(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)
        print(f"Created directory: {directory}")

def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <modules_json_file> <destination_directory_prefix>")
        sys.exit(1)

    modules_filename = sys.argv[1]
    dir_prefix = sys.argv[2]

    ensure_dir(dir_prefix)

    try:
        with open(modules_filename, 'r') as file:
            modules_data = json.load(file)
    except FileNotFoundError:
        print(f"Error: Modules file not found: {modules_filename}")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {modules_filename}")
        sys.exit(1)

    if 'modules' not in modules_data or not isinstance(modules_data['modules'], list):
        print(f"Error: JSON file must contain a top-level key 'modules' with a list value.")
        sys.exit(1)

    print("-" * 20)
    for m in modules_data['modules']:
        if not all(k in m for k in ('name', 'url', 'branch')):
             print(f"Warning: Skipping module entry due to missing key (needs 'name', 'url', 'branch'): {m}")
             continue

        repo_name = m['name']
        repo_url = m['url']
        repo_branch = m['branch']
        repo_dest = os.path.join(dir_prefix, repo_name)

        print(f"\nProcessing repository: {repo_name}")
        print(f"  URL: {repo_url}")
        print(f"  Branch: {repo_branch}")
        print(f"  Destination: {repo_dest}")

        try:
            if os.path.exists(repo_dest):
                print(f"  Repository directory exists: {repo_dest}")
                try:
                    repo = git.Repo(repo_dest)
                    print(f"  Opened existing repository.")

                    if not isinstance(repo, git.Repo):
                         raise InvalidGitRepositoryError(f"Path exists but is not a valid git repository: {repo_dest}")

                    if repo.is_dirty(untracked_files=True):
                        print("  Warning: Repository has uncommitted changes or untracked files. Skipping pull.")
                        continue # Skip to the next module

                    if 'origin' not in repo.remotes:
                        print(f"  Warning: 'origin' remote not found in {repo_dest}. Attempting to add it.")
                        try:
                            origin = repo.create_remote('origin', repo_url)
                            print(f"  Added 'origin' remote pointing to {repo_url}")
                        except Exception as e_remote:
                             print(f"  Error adding remote 'origin': {e_remote}. Skipping pull.")
                             continue
                    else:
                        origin = repo.remotes.origin
                        if origin.url != repo_url:
                             print(f"  Warning: Origin URL mismatch ({origin.url}). Updating to {repo_url}.")
                             origin.set_url(repo_url)


                    print("  Fetching changes from origin...")
                    origin.fetch()

                    current_branch = repo.active_branch
                    print(f"  Current branch: {current_branch.name}")

                    if current_branch.name != repo_branch:
                        print(f"  Switching to target branch: {repo_branch}...")
                        try:
                            if repo_branch in repo.heads:
                                target_head = repo.heads[repo_branch]
                            elif repo_branch in origin.refs:
                                print(f"  Creating local branch '{repo_branch}' to track 'origin/{repo_branch}'...")
                                target_head = repo.create_head(repo_branch, origin.refs[repo_branch])
                                target_head.set_tracking_branch(origin.refs[repo_branch])
                            else:
                                print(f"  Error: Branch '{repo_branch}' not found locally or remotely on 'origin'. Skipping pull.")
                                continue # Skip pull for this repo

                            target_head.checkout()
                            print(f"  Successfully checked out branch: {repo_branch}")
                            current_branch = repo.active_branch # Update current branch reference
                        except GitCommandError as e_checkout:
                            print(f"  Error checking out branch {repo_branch}: {e_checkout}. Skipping pull.")
                            continue # Skip pull if checkout failed
                    else:
                        print(f"  Already on target branch: {repo_branch}")


                    print(f"  Pulling changes for branch {current_branch.name}...")
                    pull_info = origin.pull()

                    if any(info.flags & git.remote.FetchInfo.FAST_FORWARD for info in pull_info):
                         print("  Pull completed (fast-forward).")
                    elif any(info.flags & git.remote.FetchInfo.HEAD_UPTODATE for info in pull_info):
                         print("  Already up-to-date.")
                    else:
                         print("  Pull completed.")


                except InvalidGitRepositoryError:
                    print(f"  Error: Directory '{repo_dest}' exists but is not a valid Git repository. Skipping.")
                except GitCommandError as e:
                    print(f"  Error during Git operation (pull/fetch/checkout): {e}")
                except Exception as e:
                    print(f"  An unexpected error occurred: {e}")

            else:
                print(f"  Repository directory does not exist. Cloning...")
                try:
                    git.Repo.clone_from(repo_url, repo_dest, branch=repo_branch)
                    print("  Clone successful.")
                except GitCommandError as e:
                    print(f"  Error cloning repository: {e}")
                except Exception as e:
                     print(f"  An unexpected error occurred during clone: {e}")

        except Exception as e:
            print(f"  An critical error occurred processing {repo_name}: {e}")

        print("-" * 10) # Separator between modules

    print("\nScript finished.")


if __name__ == "__main__":
    main()
