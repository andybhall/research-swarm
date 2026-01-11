#!/usr/bin/env python3
"""Test API connectivity before running pipeline."""

import os
import sys

from dotenv import load_dotenv
load_dotenv()  # Load .env file from current directory


def test_anthropic():
    """Test Anthropic API."""
    print("Testing Anthropic API...")
    try:
        import anthropic
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-opus-4-5-20251101",
            max_tokens=100,
            messages=[{"role": "user", "content": "Say 'Anthropic API working'"}]
        )
        print(f"  ✓ {response.content[0].text}")
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def test_openrouter():
    """Test OpenRouter API."""
    print("Testing OpenRouter API...")
    try:
        import httpx
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            print("  ✗ OPENROUTER_API_KEY not set")
            return False

        response = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openai/gpt-4o",
                "max_tokens": 50,
                "messages": [{"role": "user", "content": "Say 'OpenRouter API working'"}]
            },
            timeout=30
        )
        response.raise_for_status()
        msg = response.json()["choices"][0]["message"]["content"]
        print(f"  ✓ {msg}")
        return True
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def test_execution():
    """Test subprocess code execution."""
    print("Testing code execution...")
    try:
        import subprocess
        import tempfile
        from pathlib import Path

        code = "import pandas as pd; print('Code execution working')"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            f.flush()
            result = subprocess.run(
                ['python3', f.name],
                capture_output=True,
                text=True,
                timeout=30
            )
            Path(f.name).unlink()

        if result.returncode == 0:
            print(f"  ✓ {result.stdout.strip()}")
            return True
        else:
            print(f"  ✗ Error: {result.stderr}")
            return False
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def test_dependencies():
    """Test that required packages are installed."""
    print("Testing dependencies...")
    required = ['anthropic', 'httpx', 'pandas', 'numpy']
    all_ok = True

    for pkg in required:
        try:
            __import__(pkg)
            print(f"  ✓ {pkg}")
        except ImportError:
            print(f"  ✗ {pkg} not installed")
            all_ok = False

    return all_ok


if __name__ == "__main__":
    print("\n" + "="*50)
    print("API & ENVIRONMENT TESTS")
    print("="*50 + "\n")

    results = {
        "Dependencies": test_dependencies(),
        "Anthropic": test_anthropic(),
        "OpenRouter": test_openrouter(),
        "Execution": test_execution(),
    }

    print("\n" + "="*50)
    print("RESULTS")
    print("="*50)

    all_passed = True
    for name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False

    print()

    if all_passed:
        print("All tests passed! Ready to run pipeline.")
    else:
        print("Some tests failed. Please fix issues before running pipeline.")

    sys.exit(0 if all_passed else 1)
