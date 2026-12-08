/* PCP OS x86-64 user process. The packet contains only bounded typed integers. */
#include "packet.h"
static long system_call(long op, long fd, const char *data, long len) {
    long result;
    __asm__ volatile("syscall" : "=a"(result) : "a"(op), "D"(fd), "S"(data),
                     "d"(len) : "rcx","r11","memory");
    return result;
}
static void emit(const char *s) {
    int n=0;
    while (s[n]) n++;
    system_call(1, 1, s, n);
}
static void digit(int n) {
    char c = '0' + n;
    system_call(1, 1, &c, 1);
}
static int remainder(int x, int modulus) {
    int value=0;
    for (int i=DEGREE; i>=0; i--) value=(value*x+coeff[i])%modulus;
    return value;
}
void check(void) {
    emit("FIRST_PROOF " PACKET_HASH " ");
    for (int i=0; i<CASES; i++) {
        int m=packets[i][0], witness=packets[i][1];
        int bad=-1;
        for (int r=0; r<m; r++)
            if (remainder(r,m) != 0) { bad=r; break; }
        emit("case="); digit(i);
        emit(" bad=");
        if (bad<0) emit("-"); else digit(bad);
        emit(" objection=");
        if (witness<0) emit("none");
        else if (remainder(witness,m)) emit("upheld");
        else emit("dismissed");
        emit(" decision=");
        if (bad<0 && m%divisor==0) emit("accept "); else emit("abstain ");
    }
    emit("\n");
    system_call(60,0,0,0);
    for (;;) {}
}
__asm__(".global _start\n_start:\n andq $-16,%rsp\n call check\n ud2\n");
