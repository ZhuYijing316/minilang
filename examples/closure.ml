// 闭包计数器：内部函数捕获并修改外层变量
fun makeCounter() {
    let count = 0;
    fun inc() {
        count = count + 1;
        return count;
    }
    return inc;
}

let c = makeCounter();
print(c());   // 1
print(c());   // 2
print(c());   // 3
