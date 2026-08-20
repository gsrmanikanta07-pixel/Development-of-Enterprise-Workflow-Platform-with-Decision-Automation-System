# ============================================================
# GITHUB PORTFOLIO AUDIT
#
# Uses GitHub's official public REST API (no scraping, no auth
# required for public data) to compute a rough "Portfolio
# Strength Score" from a student's public repositories.
#
# NOTE ON LINKEDIN: LinkedIn's Terms of Service prohibit
# automated scraping of profile data, and there is no public,
# free LinkedIn API for this kind of profile auditing. Rather
# than scrape LinkedIn (which would violate their ToS and could
# get a user's account restricted), this portal only audits
# GitHub automatically. For LinkedIn, prompt the student to paste
# their own summary/headline text and evaluate that text with an
# LLM instead - see audit_linkedin_text() below.
# ============================================================

import requests

GITHUB_API_BASE = "https://api.github.com"
REQUEST_TIMEOUT = 10


def _get(url: str):
    try:
        response = requests.get(
            url,
            headers={"Accept": "application/vnd.github+json"},
            timeout=REQUEST_TIMEOUT,
        )
        if response.status_code == 200:
            return response.json()
        if response.status_code == 404:
            return {"__error__": "not_found"}
        if response.status_code == 403:
            return {"__error__": "rate_limited"}
        return {"__error__": f"http_{response.status_code}"}
    except requests.RequestException as error:
        return {"__error__": str(error)}


def audit_github_profile(github_username: str) -> str:
    """
    Fetches public profile + repo data for `github_username` and
    returns a markdown summary with a heuristic Portfolio Strength
    Score (0-100).
    """
    github_username = github_username.strip().lstrip("@")

    profile = _get(f"{GITHUB_API_BASE}/users/{github_username}")
    if "__error__" in profile:
        err = profile["__error__"]
        if err == "not_found":
            return f"⚠️ GitHub user `{github_username}` was not found. Check the username and try again."
        if err == "rate_limited":
            return (
                "⚠️ GitHub API rate limit reached for unauthenticated requests. "
                "Try again in a few minutes, or add a GITHUB_TOKEN to .env for higher limits."
            )
        return f"⚠️ Could not reach GitHub API: {err}"

    repos = _get(f"{GITHUB_API_BASE}/users/{github_username}/repos?per_page=100&sort=updated")
    if isinstance(repos, dict) and "__error__" in repos:
        repos = []

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    languages = {}
    for r in own_repos:
        lang = r.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1

    repos_with_description = sum(1 for r in own_repos if r.get("description"))
    recently_active = sum(1 for r in own_repos if r.get("pushed_at", "") >= "2025-01-01")

    # ------------------------------------------------------------
    # Heuristic score (0-100). Intentionally simple and transparent
    # rather than a black-box "AI score" - each component is visible
    # to the student so they know exactly what to improve.
    # ------------------------------------------------------------
    repo_count_score = min(25, len(own_repos) * 2.5)
    star_score = min(25, total_stars * 2)
    description_score = min(20, (repos_with_description / len(own_repos) * 20) if own_repos else 0)
    activity_score = min(20, recently_active * 4)
    diversity_score = min(10, len(languages) * 2)

    portfolio_score = round(
        repo_count_score + star_score + description_score + activity_score + diversity_score
    )

    top_languages = sorted(languages.items(), key=lambda x: -x[1])[:5]
    top_repos = sorted(own_repos, key=lambda r: -r.get("stargazers_count", 0))[:5]

    lines = [
        f"## GitHub Portfolio Audit — @{github_username}",
        "",
        f"**Portfolio Strength Score: {portfolio_score}/100**",
        "",
        f"- Public repositories (excluding forks): {len(own_repos)}",
        f"- Total stars across repositories: {total_stars}",
        f"- Repositories with a description: {repos_with_description}/{len(own_repos) if own_repos else 0}",
        f"- Repositories active since 2025: {recently_active}",
        f"- Languages used: {', '.join(l for l, _ in top_languages) if top_languages else 'Not detected'}",
        "",
        "### Top Repositories",
    ]

    if top_repos:
        for r in top_repos:
            lines.append(
                f"- **{r.get('name')}** ({r.get('language') or 'Unknown language'}, "
                f"⭐ {r.get('stargazers_count', 0)}) — "
                f"{r.get('description') or 'No description provided'}"
            )
    else:
        lines.append("- No public repositories found.")

    lines += [
        "",
        "### Score Breakdown",
        f"- Repository volume: {round(repo_count_score)}/25",
        f"- Community traction (stars): {round(star_score)}/25",
        f"- Documentation (descriptions present): {round(description_score)}/20",
        f"- Recent activity: {round(activity_score)}/20",
        f"- Language diversity: {round(diversity_score)}/10",
        "",
        "*This score is a transparent heuristic based on public repo metadata "
        "(count, stars, descriptions, recency, language variety) - it is not a "
        "measure of code quality and should be one input among several.*",
    ]

    return "\n".join(lines)


def audit_linkedin_text(linkedin_summary_text: str) -> str:
    """
    LinkedIn scraping is not implemented here because it violates
    LinkedIn's Terms of Service and there is no equivalent free
    public API. Instead, this accepts text the student pastes in
    themselves (e.g. their headline/About section) for a plain
    quality check the caller can send through an LLM prompt.

    This function only validates input; the actual evaluation
    should be done via an LLM call in the caller, e.g. by wrapping
    this text in a small prompt asking for clarity/impact feedback.
    """
    text = (linkedin_summary_text or "").strip()
    if not text:
        return "Please paste your LinkedIn headline/About text for feedback."
    if len(text) < 20:
        return "That looks too short to evaluate meaningfully - please paste more of your profile text."
    return text


# ------------------------------------------------------------
# SKILL-VS-CODEBASE CROSS-CHECK
#
# Checks whether skills a student CLAIMS (on their profile/resume)
# show up as evidence in their public GitHub activity: as a
# language actually used in their repos, or mentioned in a repo's
# topics/description/name.
#
# HONEST LIMITATION: this works well for programming languages and
# named frameworks/tools that appear in GitHub's language detection,
# repo topics, or descriptions (Python, React, Docker, Flask, etc).
# It CANNOT verify conceptual/soft skills (communication, system
# design, teamwork) since those don't show up in repo metadata -
# those are excluded from the check entirely rather than reported
# as "not found," which would be misleading.
# ------------------------------------------------------------

# Skills that cannot be verified from repo metadata - always skipped.
NON_VERIFIABLE_SKILLS = {
    "communication", "teamwork", "leadership", "problem solving",
    "problem-solving", "time management", "adaptability", "collaboration",
    "critical thinking", "system design", "presentation", "documentation",
}

# Common aliasing so "js" matches "javascript", "node" matches "node.js", etc.
SKILL_ALIASES = {
    "js": "javascript", "ts": "typescript", "node": "node.js", "nodejs": "node.js",
    "reactjs": "react", "react.js": "react", "ml": "machine learning",
    "py": "python", "postgres": "postgresql", "k8s": "kubernetes",
    "cpp": "c++", "csharp": "c#",
}

MAX_REPOS_TO_INSPECT = 8


def _normalize_skill(skill: str) -> str:
    key = str(skill or "").strip().lower()
    return SKILL_ALIASES.get(key, key)


def _get_repo_languages(owner: str, repo_name: str) -> set:
    """Full language breakdown for one repo (not just the primary
    language), so e.g. a Python repo with some embedded SQL/HTML
    still surfaces those languages."""
    data = _get(f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}/languages")
    if isinstance(data, dict) and "__error__" not in data:
        return {lang.lower() for lang in data.keys()}
    return set()


def cross_check_skills(github_username: str, claimed_skills: list) -> str:
    """
    Returns a markdown report showing which claimed skills have
    evidence in the student's public GitHub repos (languages used,
    topics, descriptions, repo names) and which don't.
    """
    github_username = github_username.strip().lstrip("@")

    if not claimed_skills:
        return "No claimed skills provided on the profile to cross-check."

    repos = _get(f"{GITHUB_API_BASE}/users/{github_username}/repos?per_page=100&sort=updated")
    if isinstance(repos, dict) and "__error__" in repos:
        err = repos["__error__"]
        if err == "not_found":
            return f"⚠️ GitHub user `{github_username}` was not found."
        return f"⚠️ Could not reach GitHub API: {err}"

    own_repos = [r for r in repos if not r.get("fork")][:MAX_REPOS_TO_INSPECT]
    if not own_repos:
        return f"No public repositories found for `{github_username}` to cross-check skills against."

    # Build one combined text corpus (topics/description/name) plus a
    # combined language set, tracking which repo each piece of
    # evidence came from for the report.
    evidence_by_skill = {}  # normalized_skill -> set of repo names

    verifiable_skills = [
        s for s in claimed_skills if _normalize_skill(s) not in NON_VERIFIABLE_SKILLS
    ]
    skipped_skills = [
        s for s in claimed_skills if _normalize_skill(s) in NON_VERIFIABLE_SKILLS
    ]

    for repo in own_repos:
        repo_name = repo.get("name", "")
        text_corpus = " ".join([
            repo_name.lower(),
            (repo.get("description") or "").lower(),
            " ".join(t.lower() for t in repo.get("topics", []) or []),
        ])
        languages = _get_repo_languages(github_username, repo_name)

        for skill in verifiable_skills:
            norm = _normalize_skill(skill)
            if not norm:
                continue
            if norm in languages or norm in text_corpus:
                evidence_by_skill.setdefault(norm, set()).add(repo_name)

    lines = [f"### Skill Verification — @{github_username}", ""]

    verified = [s for s in verifiable_skills if _normalize_skill(s) in evidence_by_skill]
    unverified = [s for s in verifiable_skills if _normalize_skill(s) not in evidence_by_skill]

    if verified:
        lines.append("**✅ Verified in public repositories:**")
        for skill in verified:
            repo_names = sorted(evidence_by_skill[_normalize_skill(skill)])
            lines.append(f"- {skill} — seen in: {', '.join(repo_names)}")
        lines.append("")

    if unverified:
        lines.append("**⚠️ Claimed but not found in public repos:**")
        for skill in unverified:
            lines.append(f"- {skill}")
        lines.append(
            "\n*Not being visible on GitHub doesn't necessarily mean the skill is "
            "fabricated - it may live in private repos, coursework, or non-code "
            "work. But for an interviewer skimming your GitHub, these won't show "
            "up as evidence, so consider adding a small project demonstrating them.*"
        )
        lines.append("")

    if skipped_skills:
        lines.append(
            f"*Skipped (not verifiable from repo metadata): {', '.join(skipped_skills)}*"
        )

    lines.append(
        f"\n*Checked against the {len(own_repos)} most recently updated public, non-fork repositories.*"
    )

    return "\n".join(lines)
