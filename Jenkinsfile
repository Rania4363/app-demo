pipeline {
  agent any
  options { timestamps() }
  stages {
    stage('Checkout') { steps { checkout scm } }

    stage('Gitleaks') {
      steps {
        sh '''
          docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/path \
            zricethezav/gitleaks:latest detect --source=/path \
            --report-format json --report-path /path/gitleaks-report.json \
            --exit-code 1
        '''
      }
    }

    stage('KICS') {
      steps {
        sh '''
          docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/path \
            checkmarx/kics:latest scan -p /path \
            -o /path/kics-results --report-formats json \
            --fail-on high
        '''
      }
    }

    stage('Dependency-Check') {
      steps {
        withCredentials([string(credentialsId: 'nvd-api-key', variable: 'NVD_KEY'), usernamePassword(credentialsId: 'ossindex', usernameVariable: 'OSS_USER', passwordVariable: 'OSS_TOKEN')]) {
          sh '''
            mkdir -p dc-report
            docker run --rm --user "$(id -u):$(id -g)" \
              -v "$PWD":/src \
              -v /var/lib/jenkins/dc-data:/usr/share/dependency-check/data \
              owasp/dependency-check:latest \
              --scan /src --format HTML --format JSON --out /src/dc-report \
              --nvdApiKey "$NVD_KEY" --enableExperimental \
              --ossIndexUsername "$OSS_USER" --ossIndexPassword "$OSS_TOKEN" \
              --ossIndexUrl https://api.guide.sonatype.com --disableOssIndexCache \
              --failOnCVSS 7
          '''
        }
      }
    }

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

    stage('Chemins couverture') {
      steps {
        sh '''sed -i 's|<source>/app</source>|<source>/usr/src</source>|' coverage.xml'''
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
              -Dsonar.python.version=3.12 \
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
    always  { archiveArtifacts artifacts: 'coverage.xml, gitleaks-report.json, kics-results/**, dc-report/**', allowEmptyArchive: true }
    failure { echo 'Pipeline en échec' }
  }
}
