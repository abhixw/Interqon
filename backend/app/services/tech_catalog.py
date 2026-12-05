"""Deterministic technology detection.

Each entry is "Canonical|alias|alias". An alias starting with "!" is matched
case-sensitively (for words that are also ordinary English, such as "Go" or "React").
This is the ground truth for which technologies a resume mentions: the LLM may only
reference technologies this finds (or that literally appear in the text).
"""

import re
from functools import lru_cache

CATALOG: dict[str, list[str]] = {
    "languages": [
        "Python|python3", "Java|!Java", "JavaScript|js|ecmascript|es6", "TypeScript",
        "C++|cpp", "C|!C", "C#|csharp|c sharp", "Go|!Go|golang", "Rust|!Rust", "Kotlin",
        "Swift|!Swift", "Ruby|!Ruby", "PHP", "Scala", "R|!R", "Dart", "SQL", "Bash|shell scripting",
        "MATLAB", "Perl", "Haskell", "Elixir", "Solidity", "HTML|html5", "CSS|css3", "Lua",
    ],
    "frameworks": [
        "React|!React|react.js|reactjs", "Next.js|nextjs|next js", "Vue.js|vue|vuejs", "Nuxt.js|nuxt",
        "Angular|angularjs", "Svelte|sveltekit", "Redux|redux toolkit", "Tailwind CSS|tailwind|tailwindcss",
        "Bootstrap|!Bootstrap", "Material UI|mui|material-ui", "jQuery", "Vite|!Vite",
        "Node.js|node|nodejs|node js", "Express.js|!Express|expressjs|express.js", "NestJS|nest.js",
        "FastAPI|fast api", "Django|django rest framework|drf", "Flask", "Spring Boot|springboot|spring framework|spring mvc",
        "Hibernate", "ASP.NET|asp.net core|.net core|!.NET|dotnet", "Ruby on Rails|!Rails",
        "Laravel", "Gin|!Gin", "GraphQL", "Apollo|!Apollo", "Socket.IO|socket.io|socketio",
        "React Native|react-native", "Flutter", "SwiftUI", "Jetpack Compose", "Electron|!Electron",
        "TensorFlow", "PyTorch|torch", "Keras", "scikit-learn|sklearn|scikit learn", "Pandas|!Pandas|!pandas",
        "NumPy|numpy", "Matplotlib", "OpenCV", "Hugging Face|huggingface|transformers", "LangChain",
        "LlamaIndex", "Streamlit", "Celery", "SQLAlchemy", "Pydantic", "Prisma", "Mongoose",
        "Sequelize", "TypeORM", "JUnit", "Pytest", "Jest", "Cypress", "Playwright", "Selenium",
        "Mocha", "Spark|apache spark|pyspark", "Hadoop", "Kafka Streams",
    ],
    "databases": [
        "PostgreSQL|postgres|postgresql|psql", "MySQL", "SQLite", "MongoDB|mongo", "Redis",
        "Oracle Database|oracle db|oracle sql|!Oracle", "Microsoft SQL Server|sql server|mssql",
        "Cassandra", "DynamoDB", "Firebase|firestore", "Supabase", "Elasticsearch|elastic search",
        "Neo4j", "MariaDB", "CouchDB", "Pinecone", "ChromaDB|chroma", "FAISS", "Snowflake",
        "BigQuery", "Memcached", "InfluxDB", "Weaviate", "pgvector",
    ],
    "cloud": [
        "AWS|amazon web services", "AWS EC2|ec2", "AWS S3|s3", "AWS Lambda|lambda functions|!Lambda",
        "Google Cloud|gcp|google cloud platform", "Microsoft Azure|azure", "Heroku", "Vercel",
        "Netlify", "Render|!Render", "Railway|!Railway", "DigitalOcean", "Cloudflare",
    ],
    "tools": [
        "Git|!Git|!git", "GitHub|github", "GitLab", "Bitbucket", "Docker|dockerfile|docker compose|docker-compose",
        "Kubernetes|k8s", "Jenkins", "GitHub Actions", "CI/CD|ci cd|continuous integration",
        "Terraform", "Ansible", "Nginx", "Apache Kafka|kafka", "RabbitMQ", "Linux|ubuntu",
        "Postman", "Swagger|openapi", "Jira", "Figma", "Webpack", "Babel", "npm", "Yarn|!Yarn",
        "Maven", "Gradle", "Grafana", "Prometheus", "Sentry", "VS Code|vscode", "Jupyter|jupyter notebook",
        "Tableau", "Power BI|powerbi", "Excel|!Excel", "Groq", "OpenAI API|openai|gpt-4|gpt-3.5|chatgpt api",
        "Gemini API|!Gemini", "Claude API|anthropic", "Ollama", "Stripe", "Twilio", "Auth0", "Clerk|!Clerk",
    ],
    "concepts": [
        "REST APIs|rest api|restful|rest apis|!REST", "Microservices|microservice", "JWT|json web token",
        "OAuth|oauth2|oauth 2.0", "WebSockets|websocket", "Machine Learning|ml models|!ML",
        "Deep Learning", "NLP|natural language processing", "Computer Vision", "LLMs|large language models|!LLM",
        "RAG|retrieval augmented generation|retrieval-augmented generation", "Data Structures|dsa",
        "System Design", "OOP|object oriented|object-oriented|oops", "Unit Testing|unit tests",
        "Caching|!cache|redis cache", "Load Balancing|load balancer", "Message Queues|message queue",
        "Agile|scrum", "Serverless", "Web Scraping|beautifulsoup|scrapy", "ETL", "Data Analysis",
        "Authentication|authorization|auth",
    ],
}


def _alias_pattern(alias: str) -> tuple[re.Pattern, bool]:
    cs = alias.startswith("!")
    alias = alias[1:] if cs else alias
    body = re.escape(alias).replace(r"\ ", r"[\s\-]?")
    # Boundaries: not glued to letters/digits; for symbols like C++ / C# / .NET handle the edges explicitly.
    pat = rf"(?<![A-Za-z0-9_]){body}(?![A-Za-z0-9_+#])"
    return re.compile(pat, 0 if cs else re.IGNORECASE), cs


@lru_cache
def _compiled() -> list[tuple[str, str, list[re.Pattern]]]:
    out = []
    for category, entries in CATALOG.items():
        for entry in entries:
            names = entry.split("|")
            # A word listed with "!" is only matched with that exact casing, so drop its
            # case-insensitive twin (e.g. "Go|!Go" must not match the verb "go").
            cs_words = {a[1:].lower() for a in names if a.startswith("!")}
            aliases = [a for a in names if a.startswith("!") or a.lower() not in cs_words]
            out.append((category, names[0], [_alias_pattern(a)[0] for a in aliases]))
    return out


def detect(text: str) -> dict[str, list[dict]]:
    """Return {category: [{name, mentions}]} for every catalogue technology found in text."""
    found: dict[str, list[dict]] = {c: [] for c in CATALOG}
    for category, canonical, patterns in _compiled():
        spans: set[tuple[int, int]] = set()
        for p in patterns:
            spans.update(m.span() for m in p.finditer(text))
        if spans:
            found[category].append({"name": canonical, "mentions": len(spans)})
    # Single letters ("C", "R") are noisy (grades, "R&D"): keep them only when written in a list
    # of skills or followed by "programming"/"language".
    for letter in ("C", "R"):
        if any(t["name"] == letter for t in found["languages"]) and not re.search(
            rf"(?:^|[,:/|(•])\s*{letter}\s*(?:[,/|)•\n]|$)|\b{letter}\s+(?:programming|language)", text, re.MULTILINE
        ):
            found["languages"] = [t for t in found["languages"] if t["name"] != letter]
    # Capitalised "Express" starts plenty of sentences; trust it only alongside Node.js or when
    # written as "Express.js".
    if any(t["name"] == "Express.js" for t in found["frameworks"]):
        explicit = re.search(r"express\.?js", text, re.IGNORECASE)
        if not explicit and not any(t["name"] == "Node.js" for t in found["frameworks"]):
            found["frameworks"] = [t for t in found["frameworks"] if t["name"] != "Express.js"]
    for cat in found:
        found[cat].sort(key=lambda t: (-t["mentions"], t["name"].lower()))
    return found


def all_names(detected: dict[str, list[dict]]) -> list[str]:
    return [t["name"] for items in detected.values() for t in items]
