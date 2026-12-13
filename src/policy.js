// Keep decisions independent of KWin objects and display geometry.
function removalPlan(ids, currentIndex) {
    if (ids.length <= 1) {
        return null;
    }
    const focus = ids[currentIndex === 0 ? 1 : currentIndex - 1];
    const remaining = ids.slice();
    remaining.splice(currentIndex, 1);
    return { focus: focus, remaining: remaining };
}

function sameOrder(actual, expected) {
    return actual.length === expected.length &&
        expected.every(function (id, index) { return actual[index] === id; });
}
