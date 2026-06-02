#define LDR1_PIN 34
#define LDR2_PIN 35
#define LDR3_PIN 36
#define LDR4_PIN 39

const int motorAzimuthPins[4] = {16, 17, 18, 19};    // horizontal rotation
const int motorElevationPins[4] = {21, 22, 23, 5};   // vertical tilt

static const uint8_t stepSequence[8][4] = {
  {1, 0, 0, 0},
  {1, 1, 0, 0},
  {0, 1, 0, 0},
  {0, 1, 1, 0},
  {0, 0, 1, 0},
  {0, 0, 1, 1},
  {0, 0, 0, 1},
  {1, 0, 0, 1}
};

const int stepDelayMs = 3;           // motor stepping speed
const int deadZone = 200;            // minimum ADC difference before moving
const int maxStepsPerLoop = 4;       // maximum micro-steps per loop iteration

bool horizontalInverted = false;     // flip if horizontal direction is reversed
bool verticalInverted = false;       // flip if vertical direction is reversed

int currentStepIndexAz = 0;
int currentStepIndexEl = 0;

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);         // ESP32 ADC resolution 0-4095

  for (int i = 0; i < 4; i++) {
    pinMode(motorAzimuthPins[i], OUTPUT);
    pinMode(motorElevationPins[i], OUTPUT);
    digitalWrite(motorAzimuthPins[i], LOW);
    digitalWrite(motorElevationPins[i], LOW);
  }
}

void loop() {
  int ldr1 = analogRead(LDR1_PIN), ldr2 = analogRead(LDR2_PIN), ldr3 = analogRead(LDR3_PIN), ldr4 = analogRead(LDR4_PIN);
  int leftLight = ldr1 + ldr3, rightLight = ldr2 + ldr4, topLight = ldr1 + ldr2, bottomLight = ldr3 + ldr4;
  int horizontalError = leftLight - rightLight, verticalError = topLight - bottomLight;
  bool moved = moveAxis(horizontalError, motorAzimuthPins, horizontalInverted, currentStepIndexAz)
            || moveAxis(verticalError, motorElevationPins, verticalInverted, currentStepIndexEl);

  if (moved) Serial.printf("LDR: %d,%d,%d,%d  H=%d V=%d\n", ldr1, ldr2, ldr3, ldr4, horizontalError, verticalError);
  delay(150);
}

bool moveAxis(int error, const int pins[4], bool inverted, int &stepIndex) {
  if (abs(error) <= deadZone) return false;
  int direction = ((error > 0) ^ inverted) ? 1 : -1;
  int steps = min(maxStepsPerLoop, abs(error) / 500 + 1);
  for (int i = 0; i < steps; i++) stepMotor(pins, direction, stepIndex);
  return true;
}

void stepMotor(const int pins[4], int direction, int &stepIndex) {
  stepIndex = (stepIndex + direction + 8) % 8;
  for (int i = 0; i < 4; i++) digitalWrite(pins[i], stepSequence[stepIndex][i]);
  delay(stepDelayMs);
}
