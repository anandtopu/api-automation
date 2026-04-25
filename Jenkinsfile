// Declarative Jenkins pipeline.
// Mirrors the GitHub Actions workflow so a Jenkins-only shop has parity.
// Assumes a Linux agent with `docker`, `make`, and `curl` available.

pipeline {
    agent any

    options {
        timeout(time: 30, unit: 'MINUTES')
        ansiColor('xterm')
        timestamps()
        // Don't keep more than the last 20 builds — keeps the controller tidy.
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
    }

    triggers {
        // Nightly regression at 02:00 (Jenkins controller TZ).
        cron(env.BRANCH_NAME == 'main' ? 'H 2 * * *' : '')
    }

    parameters {
        choice(name: 'APP_ENV', choices: ['dev', 'staging', 'prod'], description: 'Target environment profile')
        choice(name: 'SUITE',   choices: ['smoke', 'regression', 'all'], description: 'Which markers to include')
        booleanParam(name: 'PUBLISH_ALLURE', defaultValue: true, description: 'Generate + publish Allure report')
    }

    environment {
        APP_ENV       = "${params.APP_ENV}"
        LOG_JSON      = 'true'
        UV_CACHE_DIR  = "${WORKSPACE}/.uv-cache"
        // Secrets — bind from Jenkins credentials store, never hardcoded.
        API_PASSWORD         = credentials('api-password')
        API_KEY              = credentials('api-key')
        OAUTH_CLIENT_SECRET  = credentials('oauth-client-secret')
    }

    stages {
        stage('checkout') {
            steps { checkout scm }
        }

        stage('install uv + deps') {
            steps {
                sh '''
                  curl -LsSf https://astral.sh/uv/install.sh | sh
                  export PATH="$HOME/.local/bin:$PATH"
                  uv sync --all-extras
                '''
            }
        }

        stage('static checks') {
            steps {
                sh '''
                  export PATH="$HOME/.local/bin:$PATH"
                  uv run ruff check .
                  uv run ruff format --check .
                  uv run mypy src/framework
                '''
            }
        }

        stage('start SUT') {
            steps {
                sh '''
                  export PATH="$HOME/.local/bin:$PATH"
                  nohup uv run uvicorn sut.main:app --host 0.0.0.0 --port 8000 > sut.log 2>&1 &
                  echo $! > sut.pid
                  for i in $(seq 1 40); do
                    if curl -sf http://localhost:8000/health; then break; fi
                    sleep 0.5
                  done
                '''
            }
        }

        stage('run tests') {
            steps {
                script {
                    def marker = params.SUITE == 'all' ? '' : "-m ${params.SUITE}"
                    sh """
                      export PATH=\"\$HOME/.local/bin:\$PATH\"
                      uv run pytest ${marker} -n auto --reruns 1 || true
                    """
                }
            }
            post {
                always {
                    sh 'if [ -f sut.pid ]; then kill "$(cat sut.pid)" || true; fi'
                    junit allowEmptyResults: true, testResults: 'build/junit*.xml'
                    publishHTML(target: [
                        reportName: 'Pytest HTML',
                        reportDir : 'build',
                        reportFiles: 'report.html',
                        keepAll: true,
                        alwaysLinkToLastBuild: true,
                        allowMissing: true,
                    ])
                    archiveArtifacts artifacts: 'build/**', allowEmptyArchive: true, fingerprint: true
                }
            }
        }

        stage('publish allure') {
            when { expression { return params.PUBLISH_ALLURE } }
            steps {
                allure([
                    includeProperties: false,
                    jdk: '',
                    properties: [],
                    reportBuildPolicy: 'ALWAYS',
                    results: [[path: 'build/allure-results']]
                ])
            }
        }
    }

    post {
        failure {
            // Hook your Slack/email notifier here.
            echo "Build ${env.BUILD_TAG} failed — see ${env.BUILD_URL}"
        }
    }
}
