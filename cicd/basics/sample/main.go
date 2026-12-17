package main

import "fmt"

func main() {
	total := CalcTaxIncluded(1000, 10)
	fmt.Printf("税込価格: %d円\n", total)
}
