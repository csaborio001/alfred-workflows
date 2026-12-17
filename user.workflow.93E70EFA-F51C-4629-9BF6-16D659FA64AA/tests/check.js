function run(argv) {
    function check(v){if(!v)throw Error('Playlist test failed')}
    let rows=['Zulu','Été 🎧','Deep Techno','Deep Techno','A.b'].map((name,i)=>({name,id:String(i),path:'Folder '+i}))
    let a=JSON.parse(JSON.stringify(results(rows,'  DEEP tech '))).items
    check(a.length===2 && a[0].arg===a[0].uid && a[0].subtitle!==a[1].subtitle)
    check(results(rows,'été 🎧').items[0].valid && results(rows,'.').items[0].title==='A.b')
    check(results(rows,'').items[0].title==='A.b' && !results([], '').items[0].valid && !results(rows,'xyz').items[0].valid)
    let dir=argv[0], count=0,load=()=>{count++;return rows}
    cached(dir,false,load);cached(dir,false,load);check(count===1)
    for(let data of ['bad','{"time":1,"rows":[]}']){
        $(data).writeToFileAtomicallyEncodingError(dir+'/playlists.json',true,4,null)
        cached(dir,false,load)
    }
    cached(dir,true,load);check(count===4)
    return 'Tests passed'
}
