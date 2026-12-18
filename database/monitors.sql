SELECT json_group_array(json_object(
 'id',id,'name',name,'url',url,'interval',interval,'timeout',timeout,'expected',expected,
 'status',CASE WHEN paused THEN 'paused' ELSE coalesce((SELECT CASE online WHEN 1 THEN 'online' ELSE 'offline' END FROM checks WHERE monitor=m.id ORDER BY id DESC LIMIT 1),'pending') END,
 'uptime',(SELECT round(avg(online)*100,2) FROM checks WHERE monitor=m.id),
 'history',json((SELECT json_group_array(json_object('ms',ms,'code',code,'online',online,'at',checked)) FROM (SELECT * FROM checks WHERE monitor=m.id ORDER BY id DESC LIMIT 30))),
 'incidents',json((SELECT json_group_array(json_object('start',datetime(started,'unixepoch'),'end',datetime(recovered,'unixepoch'))) FROM (SELECT * FROM incidents WHERE monitor=m.id ORDER BY id DESC LIMIT 100)))
)) FROM (SELECT * FROM monitors WHERE owner=?1 AND instr(lower(name||' '||url),lower(?2))>0 ORDER BY id DESC LIMIT 20 OFFSET max(0,CAST(?3 AS INTEGER))*20) m;
