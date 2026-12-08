// Aurora installation: read a 3-axis magnetometer and send the field to TouchDesigner.
//
// Output, 30 times a second at 115200 baud, one line per reading:  x y z   (microtesla)
// TouchDesigner (installation/td/state.py) works out the quiet baseline and how much a magnet disturbs it.
//
// Works with the common GY-271 boards without any library. They carry one of two chips, found automatically:
//   QMC5883L at I2C address 0x0D (most boards sold today)
//   HMC5883L at I2C address 0x1E (older boards)
// Wiring (Arduino Uno / Nano): VCC -> 5V (or 3.3V), GND -> GND, SDA -> A4, SCL -> A5.
// On boards with SDA/SCL pins (Uno R3/R4, Leonardo), you can use those instead.

#include <Wire.h>

const uint8_t QMC = 0x0D, HMC = 0x1E;
uint8_t chip = 0;

bool present(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

void writeReg(uint8_t addr, uint8_t reg, uint8_t val) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

bool readRegs(uint8_t addr, uint8_t reg, uint8_t *buf, uint8_t n) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, n) != n) return false;
  for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  delay(50);
  if (present(QMC)) {
    chip = QMC;
    writeReg(QMC, 0x0B, 0x01);   // set/reset period, as the datasheet recommends
    writeReg(QMC, 0x09, 0x1D);   // continuous, 200 Hz, range 8 gauss, oversampling 512
  } else if (present(HMC)) {
    chip = HMC;
    writeReg(HMC, 0x00, 0x78);   // 8-sample average, 75 Hz
    writeReg(HMC, 0x01, 0xE0);   // range 8.1 gauss, so a magnet close by does not overflow at once
    writeReg(HMC, 0x02, 0x00);   // continuous
  }
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last < 33) return;
  last = millis();

  if (!chip) {                    // nothing found: say so once a second, so the problem shows in the Serial Monitor
    static unsigned long warned = 0;
    if (millis() - warned > 1000) { warned = millis(); Serial.println("# no magnetometer found, check wiring"); }
    return;
  }

  uint8_t b[6];
  float x, y, z;
  if (chip == QMC) {
    if (!readRegs(QMC, 0x00, b, 6)) return;
    // little-endian X, Y, Z. 8 gauss range: 3000 counts per gauss, 1 gauss = 100 uT
    x = (int16_t)(b[1] << 8 | b[0]) / 30.0;
    y = (int16_t)(b[3] << 8 | b[2]) / 30.0;
    z = (int16_t)(b[5] << 8 | b[4]) / 30.0;
  } else {
    if (!readRegs(HMC, 0x03, b, 6)) return;
    // big-endian, in the order X, Z, Y. 8.1 gauss range: 230 counts per gauss
    x = (int16_t)(b[0] << 8 | b[1]) / 2.3;
    z = (int16_t)(b[2] << 8 | b[3]) / 2.3;
    y = (int16_t)(b[4] << 8 | b[5]) / 2.3;
  }
  Serial.print(x, 1); Serial.print(' ');
  Serial.print(y, 1); Serial.print(' ');
  Serial.println(z, 1);
}
