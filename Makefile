NASM = nasm
CC = gcc
CFLAGS = -O3 -mavx512f -mavx512dq -fopenmp -Wall -Wextra
LDFLAGS = -lm -fopenmp
TARGET = babylon_omp
all: $(TARGET)
cycle_run_avx512_omp.o: src/cycle_run_avx512_omp.asm
$(NASM) -f elf64 $< -o $@
$(TARGET): src/main_omp.c cycle_run_avx512_omp.o
$(CC) $(CFLAGS) $^ -o $@ $(LDFLAGS)
run: $(TARGET)
./$(TARGET)
python3 scripts/plot_arnold_map.py
clean:
rm -f *.o $(TARGET) arnold_map.csv arnold_fractional_plateaus.png
