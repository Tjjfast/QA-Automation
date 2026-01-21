# WorkflowPro Test Automation Framework

Comprehensive test automation framework for WorkflowPro - a multi-tenant B2B SaaS platform.

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- pip (Python package manager)
- Node.js (for Playwright browsers)
- BrowserStack account (for mobile testing)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/your-org/workflowpro-test-automation.git
   cd workflowpro-test-automation
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   playwright install
   ```

4. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

### Running Tests

#### Run all tests:
```bash
pytest -v
```

#### Run API tests only:
```bash
pytest tests/api/ -v
```

#### Run UI tests only:
```bash
pytest tests/ui/ -v
```

#### Run tests in parallel:
```bash
pytest -n auto
```

#### Run with Allure reporting:
```bash
pytest --alluredir=./allure-results
allure serve ./allure-results
```

## 🧩 Project Structure

```
workflowpro-test-automation/
├── config/              # Configuration files
├── core/                # Core framework components
├── pages/               # Page object models
├── tests/               # Test cases
├── utilities/           # Helper functions
├── reports/             # Test reports
└── docs/                # Documentation
```

## 🔐 Environment Setup

1. Copy `.env.example` to `.env`
2. Update the following variables:
   ```
   # API Configuration
   BASE_API_URL=https://api.workflowpro.com
   
   # BrowserStack
   BROWSERSTACK_USERNAME=your_username
   BROWSERSTACK_ACCESS_KEY=your_access_key
   
   # Test Users
   ADMIN_EMAIL=admin@example.com
   ADMIN_PASSWORD=your_secure_password
   
   # Tenants
   TENANT_1=company1
   TENANT_2=company2
   ```

## 📊 Reporting

Test reports are generated in the `reports` directory. For detailed HTML reports:

```bash
pytest --html=reports/report.html --self-contained-html
```

## 🤝 Contributing

1. Create a feature branch
2. Write tests for new functionality
3. Ensure all tests pass
4. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
