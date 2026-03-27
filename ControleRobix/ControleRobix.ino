#include <Servo.h>

Servo servo1; // create servo object to control a servo
Servo servo2;
Servo servo3;
Servo servo4;
Servo servo5;
Servo servo6;
int servoPin1 = 8;
int servoPin2 = 9;
int servoPin3 = 10;
int servoPin4 = 11;
int servoPin5 = 12;
int servoPin6 = 13;
int angleprevious1 = 90;
int angleprevious2 = 90;
int angleprevious3 = 90;
int angleprevious4 = 90;
int angleprevious5 = 90;
int angleprevious6 = 90;
int tempo = 15;

String inputLine = "";

void setup()
{
  Serial.begin(9600);
  servo1.attach(servoPin1); // attaches the servo on pin 9 to the servo object
  servo2.attach(servoPin2);
  servo3.attach(servoPin3);
  servo4.attach(servoPin4);
  servo5.attach(servoPin5);
  servo6.attach(servoPin6);
}

void loop()
{
  checkSerial();
}

void moveServo(int servoNum, int targetAngle) {
  int *prevAngle;
  Servo *s;

  // Seleciona o servo e a variável de ângulo anterior (simplificado)
  if(servoNum == 1) { s = &servo1; prevAngle = &angleprevious1; }
  else if(servoNum == 2) { s = &servo2; prevAngle = &angleprevious2; }
  else if(servoNum == 3) { s = &servo3; prevAngle = &angleprevious3; }
  else if(servoNum == 4) { s = &servo4; prevAngle = &angleprevious4; }
  else if(servoNum == 5) { s = &servo5; prevAngle = &angleprevious5; }
  else if(servoNum == 6) { s = &servo6; prevAngle = &angleprevious6; }

  int step = (*prevAngle < targetAngle) ? 1 : -1; // Define se sobe ou desce o ângulo

  for (int i = *prevAngle; i != targetAngle; i += step) {
    s->write(i);
    delay(tempo);
  }
  s->write(targetAngle); // Garante que chegou no destino exato
  *prevAngle = targetAngle;
}

void checkSerial()
{
  while (Serial.available() > 0)
  {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r')
    {
      if (inputLine.length() > 0)
      {
        processSerialCommand(inputLine);
        inputLine = "";
      }
    }
    else
    {
      inputLine += c;
    }
  }
}

void processSerialCommand(String cmd)
{
  cmd.trim();
  if (cmd.length() < 1)
    return;

  char c = toupper(cmd.charAt(0));

  if (isDigit(c))
  {
    int servo = cmd.substring(0, 1).toInt(); // get servo number
    int angle = cmd.substring(2).toInt();    // get angle
    //Serial.print("Servo selecionado: ");
    Serial.println(servo);
    //Serial.print("Ângulo posicionado: ");
    Serial.println(angle);
    moveServo(servo, angle);
    // Manda um OK para o Python
    Serial.println("OK");
  }
  else
  {
    return;
  }
}