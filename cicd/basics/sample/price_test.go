package main

import "testing"

func TestCalcTaxIncluded(t *testing.T) {
	got := CalcTaxIncluded(1000, 10)
	want := 1100
	if got != want {
		t.Fatalf("CalcTaxIncluded(1000, 10) = %d; want %d", got, want)
	}
}
