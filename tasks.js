async function promisePool(functions, n) {
    const results = new Array(functions.length);
    let nextIndex = 0;
    let failed = false;

    async function worker() {
        try {
            while (!failed && nextIndex < functions.length) {
                const index = nextIndex++;
                results[index] = await functions[index]();
            }
        } catch (error) {
            failed = true;
            throw error;
        }
    }

    const workers = Array.from({ length: Math.min(n, functions.length) }, () => worker());
    await Promise.all(workers);
    return results;
}

const sleep = (ms) => new Promise(r => setTimeout(r, ms));
 
const functions = [
  () => sleep(300).then(() => 1),
  () => sleep(200).then(() => 2),
  () => sleep(100).then(() => 3),
];

function allSettled(promises) {
    const outcomes = Array.from(promises, (promise) =>
        Promise.resolve(promise).then(
            (value) => ({ status: 'fulfilled', value }),
            (reason) => ({ status: 'rejected', reason }),
        ),
    );

    return Promise.all(outcomes);
}

async function main(params) {
    const results = await allSettled([promisePool(functions, 2)]);
    console.log(results);
}

main();
