// Stepper_Test_2CH.ino
// ESP32 sketch for two 28BYJ-48 stepper motors via ULN2003 drivers

const int motor1Pins[4] = {16, 17, 18, 19};
const int motor2Pins[4] = {21, 22, 23, 5};

static const int stepSequence[8][4] = {
  {1, 0, 0, 0},
  {1, 1, 0, 0},
  {0, 1, 0, 0},
  {0, 1, 1, 0},
  {0, 0, 1, 0},
  {0, 0, 1, 1},
  {0, 0, 0, 1},
  {1, 0, 0, 1}
};

long currentPosition1 = 0;
long currentPosition2 = 0;
const long stepsPerRevolution = 4096;
const int stepDelayMs = 2;

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 4; i++) {
    pinMode(motor1Pins[i], OUTPUT);
    pinMode(motor2Pins[i], OUTPUT);
    digitalWrite(motor1Pins[i], LOW);
    digitalWrite(motor2Pins[i], LOW);
  }
  Serial.println("Stepper controller ready");
}

void loop() {
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() > 0) {
      int target1 = -1;
      int target2 = -1;
      parseCommand(line, target1, target2);

      if (target1 >= 0 && target2 >= 0) {
        moveTo(target1, target2);
        Serial.printf("Moved to %d°, %d°\n", target1, target2);
      } else {
        Serial.println("Invalid command. Use Axxx Bxxx");
      }
    }
  }
}

void parseCommand(const String &line, int &angle1, int &angle2) {
  angle1 = -1;
  angle2 = -1;

  int aIndex = line.indexOf('A');
  int bIndex = line.indexOf('B');
  if (aIndex >= 0 && bIndex >= 0) {
    String aValue = line.substring(aIndex + 1, bIndex);
    String bValue = line.substring(bIndex + 1);
    aValue.trim();
    bValue.trim();
    if (aValue.length() > 0 && bValue.length() > 0) {
      angle1 = aValue.toInt();
      angle2 = bValue.toInt();
    }
  } else {
    // Support comma-separated fallback format: 120,240
    int commaIndex = line.indexOf(',');
    if (commaIndex >= 0) {
      angle1 = line.substring(0, commaIndex).toInt();
      angle2 = line.substring(commaIndex + 1).toInt();
    }
  }

  if (angle1 < 0 || angle1 > 360 || angle2 < 0 || angle2 > 360) {
    angle1 = -1;
    angle2 = -1;
  }
}

void moveTo(int angle1, int angle2) {
  long targetPosition1 = map(angle1, 0, 360, 0, stepsPerRevolution);
  long targetPosition2 = map(angle2, 0, 360, 0, stepsPerRevolution);

  long delta1 = targetPosition1 - currentPosition1;
  long delta2 = targetPosition2 - currentPosition2;
  long steps1 = abs(delta1);
  long steps2 = abs(delta2);
  int direction1 = (delta1 >= 0) ? 1 : -1;
  int direction2 = (delta2 >= 0) ? 1 : -1;

  long maxSteps = max(steps1, steps2);
  long stepIndex1 = currentPosition1 % 8;
  long stepIndex2 = currentPosition2 % 8;
  if (stepIndex1 < 0) stepIndex1 += 8;
  if (stepIndex2 < 0) stepIndex2 += 8;

  for (long i = 0; i < maxSteps; i++) {
    if (i < steps1) {
      stepIndex1 = (stepIndex1 + direction1 + 8) % 8;
      writeMotor(motor1Pins, stepSequence[stepIndex1]);
      currentPosition1 += direction1;
    }
    if (i < steps2) {
      stepIndex2 = (stepIndex2 + direction2 + 8) % 8;
      writeMotor(motor2Pins, stepSequence[stepIndex2]);
      currentPosition2 += direction2;
    }
    delay(stepDelayMs);
  }

  // Stop motors after motion
  stopMotor(motor1Pins);
  stopMotor(motor2Pins);
}

void writeMotor(const int pins[4], const int power[4]) {
  for (int i = 0; i < 4; i++) {
    digitalWrite(pins[i], power[i] ? HIGH : LOW);
  }
}

void stopMotor(const int pins[4]) {
  for (int i = 0; i < 4; i++) {
    digitalWrite(pins[i], LOW);
  }
}
