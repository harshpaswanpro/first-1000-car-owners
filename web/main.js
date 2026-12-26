import { play } from './case.js'
import { yard } from './scene.js'
const T = { 0: 116, 1: 63, 2: 114, 3: 59, 4: 94, 5: 51, 6: 93, 7: 48, 8: 72, 9: 33, 10: 70, 11: 25, 12: 51, 13: 26, 14: 49, 15: 19 }, L = [[1, 'A better invitation', 'Eight in 100 car owners come, not four', 'better invitation'], [2, 'Two more people', 'Each bill is checked twice as fast', 'faster checks'], [4, 'Bring a friend', 'New users bring twice as many friends', 'bring a friend'], [8, 'Biggest towers first', 'Start where most cars are parked', 'biggest first']], cars = m => Math.max(1, Math.min(10, Math.round(330 / T[m])))
play({
  repo: 'first-1000-car-owners', world: yard, look: { exposure: .92, bloom: .1, threshold: 1.5, vignette: .2 }, env: .55, bakeAt: [0, 2, 2], first: { cars: 6, now: true }, replay: 'Open the stall',
  views: { intro: t => t ? [[2.4, 2.8, 10.5], [-.3, 1.3, -1], 58] : [[3.0, 2.3, 8.2], [-2.7, 2.2, -1], 50], play: t => t ? [[1.0, 3.3, 11], [.4, .4, -1], 60] : [[1.2, 2.9, 8.8], [.6, 1.0, -1], 54], story: t => t ? [[-1.0, 2.9, 10.8], [.2, 1.0, -1], 58] : [[-1.6, 2.4, 8.4], [2.5, 2.0, -1], 50] },
  game(api) {
    let m = 0; api.set({ cars: cars(0), now: true })
    const count = () => L.filter(l => m & l[0]).length
    const draw = end => { const e = api.html(`<div class="need"><b>${T[m]}</b><span>weekend stops to reach 1,000 users</span></div>` + L.map(l => `<button class="lv ${m & l[0] ? 'on' : ''}" data-m="${l[0]}" ${end || count() === 2 && !(m & l[0]) ? 'disabled' : ''}><b>${l[1]}</b><small>${l[2]}</small></button>`).join('')); if (!end) e.querySelectorAll('.lv').forEach(b => b.onclick = () => { m ^= +b.dataset.m; api.set({ cars: cars(m) }); api.snd.tone([440, 550]); draw() }) }
    const go = () => { const ok = T[m] === 33; draw(true); api.snd[ok ? 'good' : 'bad'](); api.say(ok ? '33 stops. The best pair' : `${T[m]} stops. The best pair needs 33`, ok ? 'More people at each stop, and the biggest stops first.' : `A better invitation and the biggest towers first. ${m & 2 ? 'Faster checks hardly help, because the queue is short.' : 'Turnout matters more than anything you do at the table.'}`); api.acts([['See the answer', api.story, 'go'], ['Try again', api.again]]) }
    draw(); api.say('You can afford two improvements', 'A new app checks car service bills. You put up a stall at apartment towers and ask people to bring their last bill. Now, with random towers, it takes 116 stops to find 1,000 users. What do you improve?'); api.acts([['Open the stall', () => count() === 2 ? go() : api.say('Choose two', `You have chosen ${count()}.`), 'go']], false)
  },
  steps: [
    ['1 in 40', 'car owners has a bill this week', 'A car goes to service about 1.3 times a year. So waiting for new bills is hopeless. But most people have an old one at home.', { cars: 1 }],
    ['78 stops', 'over 20 weekends reach 1,000 users', 'That is a real route for one team through Bengaluru, 643 km long, if 4 in 100 car owners come with a bill.', { cars: 4 }],
    ['72 to 33', 'stops, if twice as many people come', 'Nothing else comes close. Checking the bills twice as fast saves only 2 stops, because the queue is short.', { cars: 10 }],
    ['2%', 'turnout, and it never works', 'At 2 in 100 there are not enough towers in the city. So the first weekend must test the invitation, not the stall.', { cars: 1 }],
    ['14,487', 'real places on the map', 'Towers, floors and roads are real. Turnout and sign-ups are my guesses, and with random guesses 15% of 2,000 runs never reach 1,000. <a href="tool/">Open the full map</a> and drive the route.', { cars: 6 }]]
})
