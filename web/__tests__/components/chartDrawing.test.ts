import { describe, expect, it } from 'vitest'
import { chartDomain, chartLegend } from '@/charts/chartDrawing'

describe('transcript chart axes', () => {
    it.each([
        [[72,25],true,[0,80]], [[68,84],true,[0,100]], [[46,62],false,[42,66]],
        [[42,79],false,[30,90]], [[27,71],false,[15,75]], [[1,10],false,[0,12]],
        [[48,71],false,[45,81]], [[560,897],true,[0,1000]], [[6.5,43.5],true,[0,60]],
    ] as [number[],boolean,number[]][])('fits %j to the live scale', (data,bar,expected) => {
        expect(chartDomain(data,bar)).toEqual(expected)
    })

    it('retains explicit bounds', () => {
        expect(chartDomain([29,76],true,0,100)).toEqual([0,100])
    })

    it('preserves ring colours when sorting a legend', () => {
        const legend=chartLegend({chartType:'pie',nameKey:'site',valueKey:'n',series:[{dataKey:'n'}],
            data:[{site:'West',n:2},{site:'East',n:1}]})
        expect(legend).toEqual([{label:'East',index:1},{label:'West',index:0}])
    })
})
