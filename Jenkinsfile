pipeline {
  agent any
  options { timestamps() }
  stages {
    stage('Checkout') { steps { checkout scm } }

    stage('Tests unitaires') {
      steps {
        sh '''
          docker run --rm -v "$PWD":/app -w /app python:3.12-slim sh -c \
            "pip install -q -r requirements.txt pytest-cov && \
             pytest --cov=app --cov-report=xml && \
             chown -R $(id -u):$(id -g) /app"
        '''
      }
    }

    stage('SonarQube') {
      steps {
        withSonarQubeEnv('sonarqube') {
          sh '''
            docker run --rm --user "$(id -u):$(id -g)" \
              -e SONAR_HOST_URL="$SONAR_HOST_URL" \
              -e SONAR_TOKEN="$SONAR_AUTH_TOKEN" \
              -e SONAR_USER_HOME=/sonar-cache \
              -v /var/lib/jenkins/sonar-cache:/sonar-cache \
              -v "$PWD":/usr/src \
              sonarsource/sonar-scanner-cli \
              -Dsonar.projectKey=app-demo \
              -Dsonar.working.directory=/usr/src/.scannerwork \
              -Dsonar.sources=. \
              -Dsonar.exclusions=test_app.py \
              -Dsonar.python.coverage.reportPaths=coverage.xml
          '''
        }
      }
    }

    stage('Quality Gate') {
      steps {
        timeout(time: 5, unit: 'MINUTES') {
          waitForQualityGate abortPipeline: true
        }
      }
    }
  }
  post {
    always  { archiveArtifacts artifacts: 'coverage.xml', allowEmptyArchive: true }
    failure { echo 'Pipeline en échec' }
  }
}
