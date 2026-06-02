// LDR Test - Read 4 LDR sensors and send data via Serial

// Define LDR pins (ADC pins on ESP32)
#define LDR1_PIN 34  // GPIO34 (ADC1_CH6)
#define LDR2_PIN 35  // GPIO35 (ADC1_CH7)
#define LDR3_PIN 36  // GPIO36 (ADC1_CH0)
#define LDR4_PIN 39  // GPIO39 (ADC1_CH3)

// Variables to store LDR values
int ldr1 = 0, ldr2 = 0, ldr3 = 0, ldr4 = 0;

void setup() {
  // Initialize Serial communication at 115200 baud
  Serial.begin(115200);
  delay(1000);
  
  // Set ADC resolution to 12-bit (0-4095)
  analogReadResolution(12);
  
  Serial.println("LDR Sensor Test Started");
  Serial.println("Reading 4 LDRs...");
}

void loop() {
  // Read all 4 LDR sensors
  ldr1 = analogRead(LDR1_PIN);
  ldr2 = analogRead(LDR2_PIN);
  ldr3 = analogRead(LDR3_PIN);
  ldr4 = analogRead(LDR4_PIN);
  
  // Send data in format: L1:value1,L2:value2,L3:value3,L4:value4
  Serial.print("L1:");
  Serial.print(ldr1);
  Serial.print(",L2:");
  Serial.print(ldr2);
  Serial.print(",L3:");
  Serial.print(ldr3);
  Serial.print(",L4:");
  Serial.println(ldr4);
  
  // Delay for readability (100ms)
  delay(100);
}
