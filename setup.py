"""
Setup script for AN-Encoding Source Transformer
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="an-transformer",
    version="0.1.0",
    description="Source-to-source transformer for AN-encoding C programs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="AN-Encoding Project",
    python_requires=">=3.7",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    install_requires=[
        "pycparser>=2.20",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov",
            "pylint",
            "flake8",
            "mypy",
        ],
    },
    entry_points={
        "console_scripts": [
            "an-transformer=an_transformer.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
