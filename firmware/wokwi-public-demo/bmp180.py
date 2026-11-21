
# bmp180.py
# Driver MicroPython para o sensor BMP180

import time


class BMP180:
    def __init__(self, i2c, address=0x77):
        self.i2c = i2c
        self.address = address

        # Verifica se o BMP180 foi encontrado
        if address not in i2c.scan():
            raise OSError("BMP180 nao encontrado no barramento I2C")

        self._read_calibration()

    def _read(self, register, length):
        self.i2c.writeto(self.address, bytes([register]))
        return self.i2c.readfrom(self.address, length)

    def _read_s16(self, register):
        data = self._read(register, 2)
        value = (data[0] << 8) | data[1]
        if value & 0x8000:
            value -= 65536
        return value

    def _read_u16(self, register):
        data = self._read(register, 2)
        return (data[0] << 8) | data[1]

    def _read_calibration(self):
        self.AC1 = self._read_s16(0xAA)
        self.AC2 = self._read_s16(0xAC)
        self.AC3 = self._read_s16(0xAE)
        self.AC4 = self._read_u16(0xB0)
        self.AC5 = self._read_u16(0xB2)
        self.AC6 = self._read_u16(0xB4)
        self.B1 = self._read_s16(0xB6)
        self.B2 = self._read_s16(0xB8)
        self.MB = self._read_s16(0xBA)
        self.MC = self._read_s16(0xBC)
        self.MD = self._read_s16(0xBE)

    def _read_raw_temp(self):
        self.i2c.writeto(self.address, b"\xF4\x2E")
        time.sleep_ms(5)
        return self._read_u16(0xF6)

    def _read_raw_pressure(self):
        # OSS = 0
        self.i2c.writeto(self.address, b"\xF4\x34")
        time.sleep_ms(5)
        data = self._read(0xF6, 3)
        return ((data[0] << 16) |
                (data[1] << 8) |
                data[2]) >> 8

    @property
    def temperature(self):
        UT = self._read_raw_temp()

        X1 = ((UT - self.AC6) * self.AC5) >> 15
        denominator = X1 + self.MD

        if denominator == 0:
            raise ValueError("Calibracao BMP180 invalida")

        X2 = (self.MC << 11) // denominator
        B5 = X1 + X2

        self._B5 = B5
        return ((B5 + 8) >> 4) / 10.0

    @property
    def pressure(self):
        # Atualiza B5 antes de calcular a pressao
        _ = self.temperature
        UT = self._read_raw_temp()
        X1 = ((UT - self.AC6) * self.AC5) >> 15
        X2 = (self.MC << 11) // (X1 + self.MD)
        B5 = X1 + X2

        UP = self._read_raw_pressure()
        B6 = B5 - 4000

        X1 = (self.B2 * ((B6 * B6) >> 12)) >> 11
        X2 = (self.AC2 * B6) >> 11
        X3 = X1 + X2
        B3 = (((self.AC1 * 4 + X3) << 0) + 2) >> 2

        X1 = (self.AC3 * B6) >> 13
        X2 = (self.B1 * ((B6 * B6) >> 12)) >> 16
        X3 = (X1 + X2 + 2) >> 2

        B4 = (self.AC4 * (X3 + 32768)) >> 15
        if B4 == 0:
            raise ValueError("Calibracao BMP180 invalida")

        B7 = (UP - B3) * 50000

        if B7 < 0x80000000:
            p = (B7 * 2) // B4
        else:
            p = (B7 // B4) * 2

        X1 = (p >> 8) * (p >> 8)
        X1 = (X1 * 3038) >> 16
        X2 = (-7357 * p) >> 16

        p += (X1 + X2 + 3791) >> 4
        return p