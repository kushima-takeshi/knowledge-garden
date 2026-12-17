package main

// CalcTaxIncluded は税抜き価格 price と税率 taxRate(%) から税込価格を返す。
func CalcTaxIncluded(price int, taxRate int) int {
	return price + (price * taxRate / 100)
}
