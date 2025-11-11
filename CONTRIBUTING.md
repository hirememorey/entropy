# Contributing to NBA Data Collector

Thank you for your interest in contributing to NBA Data Collector! This document provides guidelines and information for contributors.

## Development Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/nba-data-collector.git
   cd nba-data-collector
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -e .[dev]
   ```

4. **Run tests:**
   ```bash
   pytest
   ```

## Development Workflow

1. **Choose an issue** from the [issue tracker](https://github.com/yourusername/nba-data-collector/issues) or create a new one
2. **Create a feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes** following the coding standards
4. **Write tests** for new functionality
5. **Run the test suite:**
   ```bash
   pytest --cov=nba_data_collector
   ```
6. **Update documentation** if needed
7. **Commit your changes:**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```
8. **Push and create a pull request**

## Coding Standards

### Code Style
- Follow [PEP 8](https://pep8.org/) style guidelines
- Use [Black](https://black.readthedocs.io/) for code formatting
- Use [flake8](https://flake8.pycqa.org/) for linting

### Commit Messages
Use conventional commit format:
- `feat:` - New features
- `fix:` - Bug fixes
- `docs:` - Documentation changes
- `test:` - Test additions/changes
- `refactor:` - Code refactoring
- `chore:` - Maintenance tasks

### Testing
- Write unit tests for all new functionality
- Aim for >80% code coverage
- Use descriptive test names
- Test both success and failure cases

## Architecture Guidelines

### Adding New Data Types
1. Add schema definition to `nba_data_collector/schemas.py`
2. Implement collection logic in `NBADataCollector._collect_*()` method
3. Add to supported data types in README
4. Write comprehensive tests

### Adding New Database Backends
1. Create new class inheriting from `DataStore`
2. Implement all abstract methods
3. Add to `create_datastore()` factory function
4. Update configuration and documentation

### API Client Extensions
1. Add new endpoint methods to `NBAStatsClient`
2. Follow existing parameter naming conventions
3. Include proper error handling
4. Add corresponding tests

## Pull Request Process

1. **Ensure tests pass** and coverage is maintained
2. **Update documentation** for any new features
3. **Add type hints** for new functions/methods
4. **Squash commits** if there are multiple trivial commits
5. **Request review** from maintainers

## Issue Reporting

When reporting bugs, please include:
- Python version and OS
- Steps to reproduce
- Expected vs actual behavior
- Full error traceback if applicable
- NBA Data Collector version

## Code of Conduct

This project follows a code of conduct to ensure a welcoming environment for all contributors. By participating, you agree to:
- Be respectful and inclusive
- Focus on constructive feedback
- Accept responsibility for mistakes
- Show empathy towards other contributors

## License

By contributing to this project, you agree that your contributions will be licensed under the same MIT License that covers the project.
