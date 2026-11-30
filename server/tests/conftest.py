import os

TEST_ENVIRONMENT = {
    "ALLOWED_DOMAIN": "example.com",
    "DB_PASSWORD": "test",
    "DB_HOST": "localhost",
    "ANTHROPIC_API_KEY": "test",
    "GITHUB_TOKEN": "test",
    "DISPATCH_MODE": "inline",
    "NOTIFIER": "log",
}

for name, value in TEST_ENVIRONMENT.items():
    os.environ.setdefault(name, value)
