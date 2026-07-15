pipeline {
    agent any

    environment {
        APP_IMAGE = "enterprise-knowledge-assistant"
        AWS_REGION = credentials('aws-region')
        AWS_ACCOUNT_ID = credentials('aws-account-id')
        ECR_REPOSITORY = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${APP_IMAGE}"
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Install') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    python -m pip install --upgrade pip
                    pip install -e ".[dev]"
                '''
            }
        }

        stage('Quality and Test') {
            steps {
                sh '''
                    . .venv/bin/activate
                    ruff check .
                    mypy app
                    pytest --cov=app --cov-report=xml --junitxml=test-results.xml
                '''
            }
            post {
                always {
                    junit 'test-results.xml'
                    archiveArtifacts artifacts: 'coverage.xml', allowEmptyArchive: true
                }
            }
        }

        stage('SonarQube') {
            steps {
                withSonarQubeEnv('sonarqube') {
                    sh 'sonar-scanner'
                }
            }
        }

        stage('Snyk Dependencies') {
            steps {
                withCredentials([string(credentialsId: 'snyk-token', variable: 'SNYK_TOKEN')]) {
                    sh '''
                        snyk auth "$SNYK_TOKEN"
                        snyk test --severity-threshold=high
                        snyk code test --severity-threshold=high
                        snyk iac test infrastructure/terraform --severity-threshold=high
                    '''
                }
            }
        }

        stage('Build and Scan Image') {
            steps {
                sh 'docker build -t ${APP_IMAGE}:${BUILD_NUMBER} .'
                withCredentials([string(credentialsId: 'snyk-token', variable: 'SNYK_TOKEN')]) {
                    sh 'snyk container test ${APP_IMAGE}:${BUILD_NUMBER} --severity-threshold=high'
                }
            }
        }

        stage('Push Image') {
            when { branch 'main' }
            steps {
                sh '''
                    aws ecr get-login-password --region "$AWS_REGION" |
                      docker login --username AWS --password-stdin "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
                    docker tag ${APP_IMAGE}:${BUILD_NUMBER} ${ECR_REPOSITORY}:${BUILD_NUMBER}
                    docker tag ${APP_IMAGE}:${BUILD_NUMBER} ${ECR_REPOSITORY}:latest
                    docker push ${ECR_REPOSITORY}:${BUILD_NUMBER}
                    docker push ${ECR_REPOSITORY}:latest
                '''
            }
        }

        stage('Deploy Dev') {
            when { branch 'main' }
            steps {
                sh '''
                    aws ecs update-service \
                      --cluster enterprise-assistant-dev \
                      --service enterprise-assistant-dev \
                      --force-new-deployment \
                      --region "$AWS_REGION"
                '''
            }
        }
    }
}
