# Chapter 17: CI/CD Pipeline

This chapter covers continuous integration and continuous deployment practices for microservices.

## Key Concepts

- **Continuous Integration**: Automated build, test, and validation
- **Continuous Deployment**: Automated release to production
- **GitOps**: Git as single source of truth
- **Pipeline Stages**: Build, Test, Security, Deploy
- **Artifact Management**: Docker image versioning
- **Deployment Strategies**: Blue-green, canary, rolling
- **Rollback Procedures**: Quick recovery from failed deployments

## Pipelines Included

- GitHub Actions: Modern CI/CD workflow
- Jenkins: Enterprise CI/CD alternative
- Build scripts: Docker build and push
- Test automation: Unit, integration, E2E tests
- Quality checks: Linting, formatting, type checking

## Pipeline Stages

1. **Trigger**: Git push or pull request
2. **Build**: Compile and package application
3. **Test**: Run unit, integration, and E2E tests
4. **Quality**: Lint, format check, type checking
5. **Security**: Vulnerability scanning, SAST
6. **Registry**: Push Docker image to registry
7. **Deploy**: Deploy to staging, then production
8. **Verify**: Health checks and smoke tests

## File Structure
```
ch17-cicd-pipeline/
├── README.md
├── .github/workflows/
│   ├── ci.yml
│   └── cd.yml
├── Jenkinsfile
├── scripts/
│   ├── build.sh
│   ├── test.sh
│   └── deploy.sh
├── quality/
│   ├── pre-commit-config.yaml
│   └── Makefile
└── docker/
    └── Dockerfile.test
```

## Running Pipelines

### GitHub Actions
Push to repository triggers CI/CD workflows

### Jenkins
```bash
jenkins-cli build microservices-pipeline
```

### Manual Build
```bash
make build
make test
make deploy
```

## Best Practices

1. **Automated Testing**: All code must pass tests
2. **Code Review**: Require peer review before merge
3. **Security Scanning**: Scan for vulnerabilities
4. **Artifact Versioning**: Tag images with semantic versions
5. **Environment Parity**: Staging matches production
6. **Quick Rollback**: Keep previous version available
7. **Monitoring**: Track deployment metrics

## References

- GitHub Actions Documentation
- Jenkins Pipeline Documentation
- GitOps Best Practices
