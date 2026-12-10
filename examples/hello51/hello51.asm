; UART smoke test for a classic 12T 8051 near 12 MHz (measured 11.894 MHz).
; Timer 1 mode 2, SMOD=0: 2400 baud, 8N1, default TXD=P3.1.
        .org 0
        ljmp start
        .org 0030h
start:
        mov tmod,#020h
        mov th1,#0f3h
        mov tl1,#0f3h
        mov scon,#040h
        setb tr1
repeat:
        mov dptr,#message
send:
        clr a
        movc a,@a+dptr
        jz pause
        inc dptr
        mov sbuf,a
wait_tx:
        jnb ti,wait_tx
        clr ti
        sjmp send
pause:
        mov r6,#6
outer:
        mov r7,#0
middle:
        mov r5,#0
inner:
        djnz r5,inner
        djnz r7,middle
        djnz r6,outer
        sjmp repeat
message:
        ; ASCII "HELLO 51" followed by CR, LF, NUL.
        .byte 72,69,76,76,79,32,53,49,13,10,0
        .end
