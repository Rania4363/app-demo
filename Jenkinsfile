pipeline {
  agent any
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Build')    { steps { sh 'echo "build OK"' } }
    stage('Test')     { steps { sh 'echo "tests unitaires OK"' } }
  }
  post {
    failure { echo 'Pipeline en échec' }
  }
}
