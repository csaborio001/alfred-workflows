ObjC.import('Foundation')
function paths(p) {
    let parts=[], seen=new Set()
    while(true) {
        try {
            p=p.parent()
            let id=p.persistentID()
            if (!id || seen.has(id)) break
            seen.add(id)
            parts.unshift(p.name())
        } catch(e) { break }
    }
    return parts.join(' / ')
}
function discover() {
    let music=Application('Music')
    if (!music.running()) music.launch()
    let p=music.userPlaylists, ids=p.persistentID(), names=p.name(), kinds=p.specialKind()
    if (names.length!==ids.length || kinds.length!==ids.length) throw Error('Library changing')
    let folders=kinds.includes('folder') || music.folderPlaylists.length>0
    let rows=[]
    ids.forEach((id,i)=>{
        if(id && names[i] && !['Music','Library','folder'].includes(kinds[i]))
            rows.push({id,name:names[i],path:folders?paths(p[i]):''})
    })
    return rows
}
function readCache(file) {
    try {
        let data=JSON.parse(ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(file,4,null)))
        let age=Date.now()-data.time
        if(age>=0 && age<60000 && Array.isArray(data.rows) && data.rows.every(r=>
            typeof r.id==='string' && r.id && typeof r.name==='string' && typeof r.path==='string')) return data.rows
    } catch(e) {}
    return null
}
function cached(dir,force,load) {
    let file=dir+'/playlists.json'
    if(!force) {
        let rows=readCache(file)
        if(rows) return rows
    }
    let rows=load()
    $.NSFileManager.defaultManager.createDirectoryAtPathWithIntermediateDirectoriesAttributesError(dir,true,$.NSDictionary.dictionary,null)
    let ok=$(JSON.stringify({time:Date.now(),rows})).writeToFileAtomicallyEncodingError(file,true,4,null)
    if(!ok && force) throw Error('Cache unavailable')
    return rows
}
function note(title,subtitle) {return {title,subtitle,valid:false}}
function results(rows,query) {
    let fold=s=>s.normalize('NFC').toLowerCase(), q=fold(query.trim()), counts=new Map()
    rows.forEach(r=>counts.set(r.name,(counts.get(r.name)||0)+1))
    let items=rows.filter(r=>fold(r.name).includes(q))
        .sort((a,b)=>fold(a.name).localeCompare(fold(b.name)) || a.path.localeCompare(b.path))
        .map(r=>({title:r.name,uid:r.id,arg:r.id,valid:true,
            subtitle:'Open playlist in Music'+(counts.get(r.name)>1?' · '+(r.path||'Library')+' · '+r.id.slice(-6):'')}))
    if(!items.length) items.push(note(rows.length?'No matching playlists':'No playlists found',rows.length?'Try a shorter name':'Check your Music library and run plrefresh'))
    return {items,skipknowledge:true}
}
function run(argv) {
    try {
        let dir=ObjC.unwrap($.NSProcessInfo.processInfo.environment.objectForKey('alfred_workflow_cache')) ||
            ObjC.unwrap($.NSHomeDirectory())+'/Library/Caches/com.alfred.music.playlistnavigator'
        let refresh=argv[0]==='refresh', rows=cached(dir,refresh,discover)
        if(refresh) return rows.length+' playlists loaded'
        return JSON.stringify(results(rows,argv.slice(1).join(' ')))
    } catch(e) {
        let hint=String(e).includes('Cache unavailable')?'Check Alfred cache permissions':
            'Open Music, allow Alfred under Privacy & Security → Automation, then run plrefresh'
        if(argv[0]==='refresh') return 'Refresh failed. '+hint
        return JSON.stringify({items:[note('Cannot load Music playlists',hint)]})
    }
}
