pipeline {
    agent any

    environment {
        FLASK_APP = 'run.py'
        VENV_DIR = '.venv'
        IMAGE_NAME = 'smart-project-management-system'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Setup Python Environment') {
            steps {
                sh '''
                    python3 -m venv ${VENV_DIR}
                    . ${VENV_DIR}/bin/activate
                    pip install --no-cache-dir -r requirements.txt
                '''
            }
        }

        stage('Run Automated Tests') {
            steps {
                sh '''
                    . ${VENV_DIR}/bin/activate
                    pytest -v
                '''
            }
        }

        stage('Build Docker Image') {
            when {
                expression {
                    return sh(script: 'command -v docker >/dev/null 2>&1', returnStatus: true) == 0
                }
            }
            steps {
                sh "docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} -t ${IMAGE_NAME}:latest ."
            }
        }
    }

    post {
        always {
            echo 'Pipeline execution finished.'
        }
    }
}
