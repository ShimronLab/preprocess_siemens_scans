#!/bin/sh
# Install the pre-commit hook that runs tools/check_no_data.py before every commit.
cd "$(git rev-parse --show-toplevel)" && printf '#!/bin/sh\npython3 tools/check_no_data.py\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit && echo "hook installed"
