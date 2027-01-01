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
    stage('Hadolint') {
      steps {
        sh 'docker run --rm -i hadolint/hadolint:v2.12.0 hadolint --failure-threshold warning - < Dockerfile'
      }
    }
    stage('Build image') {
      steps {
        sh 'docker build --pull -t ghcr.io/rania4363/app-demo:$GIT_COMMIT .'
      }
    }
    stage('SBOM Syft') {
      steps {
        sh 'docker run --rm -v /var/run/docker.sock:/var/run/docker.sock anchore/syft:v1.33.0 docker:ghcr.io/rania4363/app-demo:$GIT_COMMIT -o cyclonedx-json > sbom.cdx.json'
        archiveArtifacts artifacts: 'sbom.cdx.json'
      }
    }
    stage('Trivy') {
      steps {
        sh '''
          trivy() {
            docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
              -v /var/lib/jenkins/trivy-cache:/root/.cache aquasec/trivy:0.76.2 image "$@"
          }
          IMG=ghcr.io/rania4363/app-demo:$GIT_COMMIT
          trivy --severity HIGH,CRITICAL $IMG > trivy-report.txt
          cat trivy-report.txt
          trivy --severity CRITICAL --ignore-unfixed --exit-code 1 $IMG
        '''
      }
      post { always { archiveArtifacts artifacts: 'trivy-report.txt', allowEmptyArchive: true } }
    }
    stage('Push et signature') {
      when { anyOf { branch 'dev'; branch 'main' } }
      steps {
        withCredentials([
          usernamePassword(credentialsId: 'ghcr-token', usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN'),
          file(credentialsId: 'cosign-key', variable: 'COSIGN_KEY'),
          string(credentialsId: 'cosign-password', variable: 'COSIGN_PASSWORD')
        ]) {
          sh '''
            export DOCKER_CONFIG="$(mktemp -d)"
            trap 'rm -rf "$DOCKER_CONFIG"' EXIT
            IMG=ghcr.io/rania4363/app-demo:$GIT_COMMIT
            echo "$GH_TOKEN" | docker login ghcr.io -u "$GH_USER" --password-stdin
            docker push $IMG
            REF=$(docker inspect --format='{{index .RepoDigests 0}}' $IMG)
            echo "Image signee : $REF"
            docker run --rm --user $(id -u):$(id -g) -e HOME=/tmp \
              -e DOCKER_CONFIG=/docker -e COSIGN_PASSWORD \
              -v "$DOCKER_CONFIG":/docker -v "$COSIGN_KEY":/cosign.key:ro \
              ghcr.io/sigstore/cosign/cosign:v3.1.3 sign --yes --key /cosign.key $REF
          '''
        }
      }
    }
    stage('Mise a jour GitOps') {
      when { branch 'main' }
      steps {
        withCredentials([sshUserPrivateKey(credentialsId: 'gitops-key', keyFileVariable: 'KEY')]) {
          sh '''
            export GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
            DIR=$(mktemp -d)
            git clone git@github.com:Rania4363/gitops-config.git "$DIR"
            cd "$DIR"
            sed -i "s|image: ghcr.io/rania4363/app-demo:.*|image: ghcr.io/rania4363/app-demo:$GIT_COMMIT|" k8s/deployment.yaml
            git config user.name "jenkins"
            git config user.email "jenkins@localhost"
            git diff --quiet || git commit -am "Deploiement app-demo $GIT_COMMIT"
            git push origin main
            rm -rf "$DIR"
          '''
        }
      }
    }
    stage('DAST OWASP ZAP') {
      when { branch 'main' }
      steps {
        sleep(time: 4, unit: 'MINUTES')
        sleep time: 4, unit: 'MINUTES'   // laisse Argo CD deployer
        script {
          sh 'mkdir -p zap-report && chmod 777 zap-report && cp zap-rules.conf zap-report/'
          def code = sh(returnStatus: true, script: '''
            docker run --rm -v "$WORKSPACE/zap-report":/zap/wrk:rw \
              ghcr.io/zaproxy/zaproxy:stable zap-baseline.py \
              -t http://192.168.192.167:30080 -c zap-rules.conf -r rapport-zap.html
          ''')
          if (code != 0 && code != 2) {
            error("ZAP : echec du scan (code ${code})")
          }
        }
      }
      post {
        always {
          archiveArtifacts artifacts: 'zap-report/rapport-zap.html', allowEmptyArchive: true
          sh 'rm -rf zap-report'
        }
      }
    }
    stage('Promotion production') {
      when { branch 'main' }
      steps {
        withCredentials([sshUserPrivateKey(credentialsId: 'gitops-key', keyFileVariable: 'KEY')]) {
          sh '''
            set -e
            export GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
            DIR=$(mktemp -d)
            git clone git@github.com:Rania4363/gitops-config.git "$DIR"
            cd "$DIR"
            sed -i "s|image: ghcr.io/rania4363/app-demo:.*|image: ghcr.io/rania4363/app-demo:$GIT_COMMIT|" prod/deployment.yaml
            git config user.name "jenkins"
            git config user.email "jenkins@localhost"
            git diff --quiet || git commit -am "Promotion production app-demo $GIT_COMMIT"
            git push origin main
            rm -rf "$DIR"
          '''
        }
      }
    }
  }
  post {
    always  { archiveArtifacts artifacts: 'coverage.xml, gitleaks-report.json, kics-results/**, dc-report/**', allowEmptyArchive: true }
    failure {
      mail to: 'raniasorkah@gmail.com',
           subject: "Echec : ${env.JOB_NAME} #${env.BUILD_NUMBER}",
           body: "Le pipeline a echoue.\nLogs : ${env.BUILD_URL}console"
    }
  }
}
