from setuptools import setup, find_packages

setup(
    name="syspulse",
    version="1.0.0",
    description="Real-time system monitoring dashboard in your terminal",
    author="zehedisodef1-oss",
    license="MIT",
    packages=find_packages(),
    py_modules=["syspulse"],
    install_requires=[
        "rich>=13.0.0",
        "psutil>=5.9.0",
    ],
    entry_points={
        "console_scripts": [
            "syspulse=syspulse:main",
        ],
    },
    python_requires=">=3.8",
)
