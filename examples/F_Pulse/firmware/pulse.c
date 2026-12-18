/* Pulse R1, STM32F103C8T6. Reset-clock HSI 8 MHz. RM0008 chapters 7, 9, 11 and 27. */
#include <stdint.h>
#include "curve.h"

static int temperature(unsigned sample) {
    if (sample < 16 || sample > 4079) return -100; /* short or open */
    int t = 0;
    while (t < 50 && sample < threshold[t]) ++t;
    return t;
}

#ifdef HOST_CHECK
#include <assert.h>
int main(void) {
    assert(temperature(0) == -100 && temperature(4095) == -100);
    assert(temperature(2048) == 25 && temperature(2047) == 25);
    for (int i = 0; i < 50; ++i) {
        assert(temperature(threshold[i]) == i);
        assert(temperature(threshold[i]-1) == i+1);
    }
    return 0;
}
#else
#define REG(addr) (*(volatile uint32_t *)(addr))
#define RCC_APB2ENR REG(0x40021018)
#define RCC_APB1ENR REG(0x4002101C)
#define GPIOA_CRL REG(0x40010800)
#define GPIOA_CRH REG(0x40010804)
#define GPIOA_IDR REG(0x40010808)
#define GPIOA_BSRR REG(0x40010810)
#define GPIOB_CRL REG(0x40010C00)
#define GPIOB_CRH REG(0x40010C04)
#define GPIOB_IDR REG(0x40010C08)
#define GPIOB_BSRR REG(0x40010C10)
#define ADC_SR REG(0x40012400)
#define ADC_CR2 REG(0x40012408)
#define ADC_SMPR2 REG(0x40012410)
#define ADC_SQR3 REG(0x40012434)
#define ADC_DR REG(0x4001244C)
#define USART2_SR REG(0x40004400)
#define USART2_DR REG(0x40004404)
#define USART2_BRR REG(0x40004408)
#define USART2_CR1 REG(0x4000440C)
#define TICK_CTRL REG(0xE000E010)
#define TICK_LOAD REG(0xE000E014)
#define TICK_VAL REG(0xE000E018)

static void reset(void);
static void fault(void) { for (;;) {} }
__attribute__((used,section(".vectors")))
static const uintptr_t vectors[16] = {0x20005000, (uintptr_t)reset, [2 ... 15] = (uintptr_t)fault};

static void wait_ms(unsigned ms) {
    while (ms--) while (!(TICK_CTRL & (1u<<16))) {}
}
static void serial(const char *s) {
    while (*s) {
        while (!(USART2_SR & (1u<<7))) {}
        USART2_DR = (uint8_t)*s++;
    }
}
static void number(unsigned n) {
    char buf[6];
    char *p = buf+5;
    *p = 0;
    do { *--p = '0'+(n%10); n/=10; } while (n);
    serial(p);
}
static void rgb(int red, int green, int blue) {
    GPIOA_BSRR = (1u<<(red ? 8 : 24)) | (1u<<(blue ? 9 : 25));
    GPIOB_BSRR = 1u<<(green ? 15 : 31);
}
static void reset(void) {
    RCC_APB2ENR |= (1u<<2)|(1u<<3)|(1u<<9); /* GPIOA, GPIOB, ADC1 */
    RCC_APB1ENR |= 1u<<17; /* USART2 */
    (void)RCC_APB1ENR;
    TICK_LOAD=7999; TICK_VAL=0; TICK_CTRL=5;
    GPIOA_BSRR=1u<<6; GPIOB_BSRR=1;
    /* PA0 analog, PA2 AF TX, PA6 pull-up. Preserve SWD pins. */
    GPIOA_CRL=(GPIOA_CRL & ~0x0F000F0Fu) | 0x08000A00u;
    GPIOA_CRH=(GPIOA_CRH & ~0xFFu) | 0x22;
    GPIOB_CRL=(GPIOB_CRL & ~0xFu) | 8;
    GPIOB_CRH=(GPIOB_CRH & ~0xF0000000u) | 0x20000000;
    USART2_BRR=833; USART2_CR1=(1u<<13)|(1u<<3);
    ADC_SMPR2=7; ADC_SQR3=0;
    ADC_CR2=1;
    wait_ms(15);
    ADC_CR2|=1u<<3; while (ADC_CR2 & (1u<<3)) {}
    ADC_CR2|=1u<<2; while (ADC_CR2 & (1u<<2)) {}
    ADC_CR2=(7u<<17)|(1u<<20)|1;
    unsigned limit=25, previous=0, stable=0, ticks=0;
    for (;;) {
        unsigned now = (!(GPIOB_IDR & 1)) | ((!(GPIOA_IDR & (1u<<6)))<<1);
        if (previous == now && stable != now) {
            if (now == 1 && limit<50) ++limit;
            if (now == 2 && limit>0) --limit;
            stable=now;
        }
        previous=now;
        if ((ticks++ % 25)==0) {
            unsigned sum=0;
            for (int i=0;i<8;++i) {
                ADC_CR2 |= 1u<<22;
                while (!(ADC_SR & 2)) {}
                sum+=ADC_DR;
            }
            unsigned raw=(sum+4)/8;
            int t=temperature(raw);
            serial("ADC="); number(raw); serial(" T=");
            if (t < 0) { serial("FAULT"); rgb(1,0,1); }
            else {
                number((unsigned)t);
                int diff=t-(int)limit;
                rgb(diff>1, diff>=-1 && diff<=1, diff < -1);
            }
            serial(" SET="); number(limit); serial("\r\n");
        }
        wait_ms(20);
    }
}
#endif
