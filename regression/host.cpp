#include <cstdint>
#include <cstdio>
#include <cstdlib>
// Host-only Arduino substitutes. Times in the trace are relative milliseconds.
constexpr int LOW=0, HIGH=1, INPUT_PULLUP=2, OUTPUT=3, SERIAL_8N1=4;
uint32_t elapsed_ms=0, origin=0;
int scenario=0;
uint32_t millis(){return origin+elapsed_ms;}
void delay(uint32_t ms){elapsed_ms+=ms;}
void pinMode(int pin,int mode){std::printf("%u MODE %d %d\n",elapsed_ms,pin,mode);}
void digitalWrite(int pin,int value){std::printf("%u WRITE %d %d\n",elapsed_ms,pin,value);}
bool within(uint32_t a,uint32_t b){return elapsed_ms>=a && elapsed_ms<b;}
int digitalRead(int pin){
  if(pin!=5 || scenario==0) return HIGH;
  if(scenario==2) return (within(485,565)||within(995,1075))?LOW:HIGH;
  // bouncing press, held press across two PINGs, short glitch, third press
  return (within(100,103)||within(106,110)||within(115,180)||
          within(182,185)||within(975,2450)||within(3100,3107)||
          within(4290,4370)) ? LOW:HIGH;
}
struct Capture {
  void begin(int baud,int mode,int rx,int tx){
    std::printf("%u UART %d %d %d %d\n",elapsed_ms,baud,mode,rx,tx);
  }
  void println(const char* s){std::printf("%u SEND %s\n",elapsed_ms,s);}
} Serial1;

#include "sketch.ino"

int main(int argc,char** argv){
  if(argc!=2) return 2;
  scenario=std::atoi(argv[1]);
  if(scenario==2) origin=UINT32_MAX-499;
  setup();
  while(elapsed_ms<21000){
    auto start=elapsed_ms;
    loop();
    if(elapsed_ms==start) ++elapsed_ms;
  }
}
